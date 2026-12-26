"""
Phase P2.2 — Forest Department ARR (Verra VM0047) & Mangrove (Verra VM0033) Scientific Engine.
Implements:
  - Chave et al. (2014) ARR & Komiyama et al. (2005) Mangrove tree-level AGB & BGB allometry
  - Deadwood decay classes, litter quadrats, and depth-wise SOC = BD * depth_cm * C%
  - VM0033 tidal wetland salinity CH4/N2O conservative gate (< 18 ppt -> IPCC 2013 Wetlands EF)
  - 90% confidence interval & Verra RME > 10% precision deduction
  - Multi-epoch removal delta accounting (standing stock alone = 0 creditable)
  - Spatial block cross-validation (prevents spatial autocorrelation data leakage)
"""
import datetime
import json
import math
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Tuple
from fastapi import HTTPException
from sqlalchemy.orm import Session

from .auth import CarbonUser
from .forestry_models import (
    ForestryEpochDelta,
    ForestryPlotTree,
    ForestrySamplePlot,
    ForestrySoilCore,
    ForestryStratum,
)
from .spine_service import _assert_tenant, _get_period_scoped, _get_project_scoped

D = Decimal
CO2_PER_C = D("44") / D("12")
Q6 = D("0.000001")
Q4 = D("0.0001")

# IPCC 2013 Wetlands Supplement Ch. 4 Table 4.14: brackish/oligohaline mangrove CH4
# 193.7 kg CH4 / ha / yr * GWP100(AR5=28) / 1000 = 5.4236 tCO2e / ha / yr
IPCC_BRACKISH_MANGROVE_CH4_TCO2E_HA_YR = D("5.4236")
VM0033_SALINITY_THRESHOLD_PPT = 18.0

DECAY_CLASS_FACTORS = {1: 0.975, 2: 0.80, 3: 0.50}
VALID_ECO_ZONES = frozenset({"ARR_UPLAND", "ARR_HILL", "SUNDARBANS_MANGROVE", "COASTAL_CHAR"})
VALID_ALLOMETRY_MODELS = frozenset({"CHAVE_2014", "KOMIYAMA_MANGROVE", "BD_LOCAL"})
VALID_SOIL_METHODS = frozenset({"CHN_DRY_COMBUSTION", "LOI_CALIBRATED", "LOI_UNCALIBRATED"})

# Two-tailed 90% Student-t critical values by degrees of freedom (exact for small plot counts)
T_90_TABLE = {
    1: 6.314, 2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015,
    6: 1.943, 7: 1.895, 8: 1.860, 9: 1.833, 10: 1.812,
    15: 1.753, 20: 1.725, 30: 1.697,
}


def _t90(df: int) -> float:
    if df <= 0:
        return 6.314
    if df in T_90_TABLE:
        return T_90_TABLE[df]
    if df > 30:
        return 1.645
    keys = sorted(T_90_TABLE.keys())
    for k in keys:
        if k >= df:
            return T_90_TABLE[k]
    return 1.645


def _q6(v: Decimal) -> Decimal:
    return v.quantize(Q6, rounding=ROUND_HALF_UP)


def _q4(v: Decimal) -> Decimal:
    return v.quantize(Q4, rounding=ROUND_HALF_UP)


def tree_biomass_kg(
    allometric_model: str,
    dbh_cm: float,
    height_m: float,
    wood_density: float,
    root_to_shoot_ratio: float = 0.24,
) -> Tuple[float, float]:
    """
    Returns (agb_kg, bgb_kg) for a single tree using deterministic peer-reviewed allometry.
    """
    if dbh_cm <= 0 or height_m <= 0 or wood_density <= 0:
        raise ValueError("DBH, height, and wood_density must be > 0.")

    if allometric_model == "KOMIYAMA_MANGROVE":
        # Komiyama et al. (2005): AGB = 0.251 * rho * D^2.46; BGB = 0.199 * rho^0.899 * D^2.22
        agb_kg = 0.251 * wood_density * (dbh_cm ** 2.46)
        bgb_kg = 0.199 * (wood_density ** 0.899) * (dbh_cm ** 2.22)
    else:
        # Chave et al. (2014) pantropical moist/wet forest: AGB = 0.0673 * (rho * D^2 * H)^0.976
        agb_kg = 0.0673 * ((wood_density * (dbh_cm ** 2) * height_m) ** 0.976)
        bgb_kg = agb_kg * root_to_shoot_ratio
    return agb_kg, bgb_kg


def create_stratum(
    db: Session,
    user: CarbonUser,
    project_id: str,
    stratum_code: str,
    stratum_name: str,
    eco_zone: str,
    allometric_model: str,
    area_ha: float,
    root_to_shoot_ratio: float = 0.24,
    carbon_fraction: Optional[float] = None,
    buffer_pool_pct: Optional[float] = None,
) -> ForestryStratum:
    proj = _get_project_scoped(db, user, project_id)
    if proj.project_type not in {"ARR", "MANGROVE"}:
        raise HTTPException(status_code=422, detail=f"Forestry strata require ARR or MANGROVE project (got {proj.project_type}).")

    ez = eco_zone.strip().upper()
    am = allometric_model.strip().upper()
    if ez not in VALID_ECO_ZONES:
        raise HTTPException(status_code=422, detail=f"Invalid eco_zone '{ez}'.")
    if am not in VALID_ALLOMETRY_MODELS:
        raise HTTPException(status_code=422, detail=f"Invalid allometric_model '{am}'.")
    if area_ha <= 0:
        raise HTTPException(status_code=422, detail="area_ha must be > 0.")

    # Default IPCC 2013 Wetlands Supplement mangrove CF = 0.451; IPCC 2019 ARR CF = 0.47
    cf = carbon_fraction if carbon_fraction is not None else (0.451 if proj.project_type == "MANGROVE" else 0.47)

    dup = db.query(ForestryStratum).filter(
        ForestryStratum.project_id == proj.id,
        ForestryStratum.stratum_code == stratum_code.strip(),
    ).first()
    if dup:
        raise HTTPException(status_code=409, detail=f"stratum_code '{stratum_code}' already exists in project.")

    row = ForestryStratum(
        organization_id=proj.organization_id,
        project_id=proj.id,
        stratum_code=stratum_code.strip(),
        stratum_name=stratum_name.strip(),
        eco_zone=ez,
        allometric_model=am,
        area_ha=float(area_ha),
        root_to_shoot_ratio=float(root_to_shoot_ratio),
        carbon_fraction=float(cf),
        buffer_pool_pct=None if buffer_pool_pct is None else float(buffer_pool_pct),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def create_sample_plot(
    db: Session,
    user: CarbonUser,
    project_id: str,
    period_id: str,
    stratum_id: str,
    plot_code: str,
    measurement_date: datetime.date,
    center_lat: float,
    center_lng: float,
    gps_accuracy_m: float = 2.0,
    plot_radius_m: float = 15.0,
    qa_remeasurement: bool = False,
    deadwood_tc_ha: float = 0.0,
    litter_tc_ha: float = 0.0,
    tidal_regime: Optional[str] = None,
    porewater_salinity_ppt: Optional[float] = None,
    redox_eh_mv: Optional[float] = None,
    water_table_cm: Optional[float] = None,
    field_sheet_artifact_id: Optional[str] = None,
    trees: Optional[List[Dict[str, Any]]] = None,
    soil_cores: Optional[List[Dict[str, Any]]] = None,
) -> ForestrySamplePlot:
    proj = _get_project_scoped(db, user, project_id)
    period = _get_period_scoped(db, user, period_id)
    if period.project_id != proj.id:
        raise HTTPException(status_code=422, detail="period_id does not belong to project.")
    stratum = db.query(ForestryStratum).filter(
        ForestryStratum.id == stratum_id,
        ForestryStratum.project_id == proj.id,
    ).first()
    if not stratum:
        raise HTTPException(status_code=404, detail="Stratum not found in project.")
    if plot_radius_m <= 0:
        raise HTTPException(status_code=422, detail="plot_radius_m must be > 0.")

    plot = ForestrySamplePlot(
        organization_id=proj.organization_id,
        project_id=proj.id,
        period_id=period.id,
        stratum_id=stratum.id,
        plot_code=plot_code.strip(),
        measurement_date=measurement_date,
        center_lat=float(center_lat),
        center_lng=float(center_lng),
        gps_accuracy_m=float(gps_accuracy_m),
        plot_radius_m=float(plot_radius_m),
        qa_remeasurement=bool(qa_remeasurement),
        deadwood_tc_ha=max(0.0, float(deadwood_tc_ha)),
        litter_tc_ha=max(0.0, float(litter_tc_ha)),
        tidal_regime=tidal_regime,
        porewater_salinity_ppt=porewater_salinity_ppt,
        redox_eh_mv=redox_eh_mv,
        water_table_cm=water_table_cm,
        field_sheet_artifact_id=field_sheet_artifact_id,
        recorded_by=user.sub,
    )
    db.add(plot)
    db.flush()

    for idx, t in enumerate(trees or [], start=1):
        dbh = float(t["dbh_cm"])
        ht = float(t["height_m"])
        if dbh < 1.0 or dbh > 300.0 or ht < 0.5 or ht > 80.0:
            raise HTTPException(status_code=422, detail=f"Tree #{idx} DBH/height out of valid field QA range.")
        db.add(ForestryPlotTree(
            organization_id=proj.organization_id,
            plot_id=plot.id,
            tree_tag=str(t.get("tree_tag") or f"T-{idx:03d}"),
            species=str(t["species"]),
            dbh_cm=dbh,
            height_m=ht,
            wood_density_g_cm3=float(t.get("wood_density_g_cm3", 0.62)),
            live_status=str(t.get("live_status", "LIVE")).upper(),
            decay_class=t.get("decay_class"),
            subplot_radius_m=t.get("subplot_radius_m"),
        ))

    for c in (soil_cores or []):
        method = str(c.get("analysis_method", "CHN_DRY_COMBUSTION")).upper()
        if method not in VALID_SOIL_METHODS:
            raise HTTPException(status_code=422, detail=f"Invalid soil core analysis_method '{method}'.")
        db.add(ForestrySoilCore(
            organization_id=proj.organization_id,
            plot_id=plot.id,
            sample_qr_code=str(c["sample_qr_code"]),
            depth_interval_cm=str(c["depth_interval_cm"]),
            depth_thickness_cm=float(c["depth_thickness_cm"]),
            bulk_density_g_cm3=float(c["bulk_density_g_cm3"]),
            organic_carbon_pct=float(c["organic_carbon_pct"]),
            analysis_method=method,
            acid_pretreated=bool(c.get("acid_pretreated", True)),
            is_blind_duplicate=bool(c.get("is_blind_duplicate", False)),
            lab_iso_17025_id=c.get("lab_iso_17025_id"),
            cert_artifact_id=c.get("cert_artifact_id"),
        ))

    db.commit()
    db.refresh(plot)
    return plot


def compute_plot_carbon_pools(plot: ForestrySamplePlot, stratum: ForestryStratum) -> Dict[str, Any]:
    """
    Computes deterministic 5-pool carbon stock (tC/ha) for a single permanent sample plot.
    SOC = sum(BD * depth_cm * C%) over primary (non-blind-duplicate) depth slices.
    """
    agb_mg_ha = 0.0
    bgb_mg_ha = 0.0
    standing_dead_mg_ha = 0.0
    qa_blockers: List[str] = []

    if plot.gps_accuracy_m > 3.0:
        qa_blockers.append(f"PLOT_GPS_ACCURACY_GT_3M ({plot.gps_accuracy_m}m)")

    for tree in plot.trees:
        r = tree.subplot_radius_m if tree.subplot_radius_m and tree.subplot_radius_m > 0 else plot.plot_radius_m
        area_ha = (math.pi * (r ** 2)) / 10000.0
        agb_kg, bgb_kg = tree_biomass_kg(
            allometric_model=stratum.allometric_model,
            dbh_cm=tree.dbh_cm,
            height_m=tree.height_m,
            wood_density=tree.wood_density_g_cm3,
            root_to_shoot_ratio=stratum.root_to_shoot_ratio,
        )
        if tree.live_status == "STANDING_DEAD":
            factor = DECAY_CLASS_FACTORS.get(tree.decay_class or 2, 0.80)
            standing_dead_mg_ha += (agb_kg * factor / 1000.0) / area_ha
        else:
            agb_mg_ha += (agb_kg / 1000.0) / area_ha
            bgb_mg_ha += (bgb_kg / 1000.0) / area_ha

    cf = stratum.carbon_fraction
    agb_tc_ha = agb_mg_ha * cf
    bgb_tc_ha = bgb_mg_ha * cf
    deadwood_tc_ha = plot.deadwood_tc_ha + (standing_dead_mg_ha * cf)
    litter_tc_ha = plot.litter_tc_ha

    soc_tc_ha = 0.0
    for core in plot.soil_cores:
        if core.analysis_method == "LOI_UNCALIBRATED":
            qa_blockers.append(f"UNVALIDATED_LOI_SOIL_CORE ({core.sample_qr_code})")
            continue
        if core.is_blind_duplicate:
            continue  # Blind duplicates are QA checks, never double-counted in stock
        soc_tc_ha += core.bulk_density_g_cm3 * core.depth_thickness_cm * core.organic_carbon_pct

    total_tc_ha = agb_tc_ha + bgb_tc_ha + deadwood_tc_ha + litter_tc_ha + soc_tc_ha
    return {
        "plot_id": plot.id,
        "plot_code": plot.plot_code,
        "center_lat": plot.center_lat,
        "center_lng": plot.center_lng,
        "agb_tc_ha": round(agb_tc_ha, 4),
        "bgb_tc_ha": round(bgb_tc_ha, 4),
        "deadwood_tc_ha": round(deadwood_tc_ha, 4),
        "litter_tc_ha": round(litter_tc_ha, 4),
        "soc_tc_ha": round(soc_tc_ha, 4),
        "total_tc_ha": round(total_tc_ha, 4),
        "porewater_salinity_ppt": plot.porewater_salinity_ppt,
        "qa_blockers": qa_blockers,
    }


def compute_period_standing_stock(db: Session, user: CarbonUser, project_id: str, period_id: str) -> Dict[str, Any]:
    """
    Aggregates 5-pool standing stocks per stratum for a single monitoring period.
    Explicitly returns creditable_tco2e = 0 (standing stock alone is never creditable without epoch delta).
    """
    proj = _get_project_scoped(db, user, project_id)
    period = _get_period_scoped(db, user, period_id)
    if period.project_id != proj.id:
        raise HTTPException(status_code=422, detail="period_id does not belong to project.")

    strata = db.query(ForestryStratum).filter(ForestryStratum.project_id == proj.id).order_by(ForestryStratum.stratum_code).all()
    stratum_summaries = []
    total_area_ha = D("0")
    total_stock_tco2e = D("0")
    all_blockers: List[str] = []

    for st in strata:
        plots = db.query(ForestrySamplePlot).filter(
            ForestrySamplePlot.period_id == period.id,
            ForestrySamplePlot.stratum_id == st.id,
        ).all()
        plot_metrics = [compute_plot_carbon_pools(p, st) for p in plots]
        for pm in plot_metrics:
            all_blockers.extend(pm["qa_blockers"])

        n = len(plot_metrics)
        if n == 0:
            mean_tc_ha = 0.0
            rme_90_pct = None
            salinities = []
        else:
            vals = [pm["total_tc_ha"] for pm in plot_metrics]
            mean_tc_ha = sum(vals) / n
            if n >= 2 and mean_tc_ha > 0:
                var = sum((v - mean_tc_ha) ** 2 for v in vals) / (n - 1)
                se = math.sqrt(var / n)
                half_width_90 = _t90(n - 1) * se
                rme_90_pct = round((half_width_90 / mean_tc_ha) * 100.0, 2)
            else:
                rme_90_pct = None
            salinities = [pm["porewater_salinity_ppt"] for pm in plot_metrics if pm["porewater_salinity_ppt"] is not None]

        # VM0033 Mangrove brackish/oligohaline CH4 check (< 18 ppt or unmeasured)
        annual_ch4_tco2e_ha = D("0")
        salinity_note = "N/A (ARR)"
        if proj.project_type == "MANGROVE":
            mean_sal = (sum(salinities) / len(salinities)) if salinities else None
            if mean_sal is None or mean_sal < VM0033_SALINITY_THRESHOLD_PPT:
                annual_ch4_tco2e_ha = IPCC_BRACKISH_MANGROVE_CH4_TCO2E_HA_YR
                salinity_note = (
                    f"Salinity {mean_sal:.1f} ppt < 18 ppt -> conservative IPCC CH4 deduction applied"
                    if mean_sal is not None
                    else "Salinity unmeasured -> conservative IPCC CH4 deduction applied"
                )
            else:
                salinity_note = f"Salinity {mean_sal:.1f} ppt >= 18 ppt -> CH4 emissions negligible per VM0033"

        area_d = D(str(st.area_ha))
        stratum_tco2e = D(str(mean_tc_ha)) * area_d * CO2_PER_C
        total_area_ha += area_d
        total_stock_tco2e += stratum_tco2e

        stratum_summaries.append({
            "stratum_id": st.id,
            "stratum_code": st.stratum_code,
            "allometric_model": st.allometric_model,
            "area_ha": st.area_ha,
            "buffer_pool_pct": st.buffer_pool_pct,
            "plot_count": n,
            "mean_total_tc_ha": round(mean_tc_ha, 4),
            "standing_stock_tco2e": str(_q4(stratum_tco2e)),
            "rme_90_pct": rme_90_pct,
            "annual_ch4_tco2e_ha_yr": str(annual_ch4_tco2e_ha),
            "vm0033_salinity_gate": salinity_note,
            "plots": plot_metrics,
        })

    return {
        "project_id": proj.id,
        "period_id": period.id,
        "methodology_code": proj.methodology_code,
        "crediting_basis": "STANDING_STOCK_ONLY_NOT_CREDITABLE",
        "creditable_tco2e": "0.000000",
        "total_area_ha": str(_q4(total_area_ha)),
        "total_standing_stock_tco2e": str(_q4(total_stock_tco2e)),
        "qa_blockers": all_blockers,
        "strata": stratum_summaries,
    }


def compute_and_record_epoch_delta(
    db: Session,
    user: CarbonUser,
    project_id: str,
    baseline_period_id: str,
    current_period_id: str,
    delta_baseline_tco2e: float,
    leakage_tco2e: float,
) -> ForestryEpochDelta:
    """
    Research only (P08, P10): the deductions below are not those of a methodology in force, and the address is closed.
    Computes multi-epoch net draft removals between baseline period t0 and current period t1.
    Deducts baseline delta, VM0033 salinity CH4 emissions, leakage, AFOLU non-permanence buffer,
    and Verra precision uncertainty discount when 90% RME > 10%.
    """
    proj = _get_project_scoped(db, user, project_id)
    p0 = _get_period_scoped(db, user, baseline_period_id)
    p1 = _get_period_scoped(db, user, current_period_id)
    if p0.project_id != proj.id or p1.project_id != proj.id:
        raise HTTPException(status_code=422, detail="Both periods must belong to the specified project.")
    if p1.end_date <= p0.end_date:
        raise HTTPException(status_code=422, detail="current_period must end strictly after baseline_period.")

    s0 = compute_period_standing_stock(db, user, project_id, baseline_period_id)
    s1 = compute_period_standing_stock(db, user, project_id, current_period_id)

    blockers = s0["qa_blockers"] + s1["qa_blockers"]
    if blockers:
        raise HTTPException(
            status_code=422,
            detail={"error": "ForestryQaBlockers", "blockers": blockers},
        )

    elapsed_days = (p1.end_date - p0.end_date).days
    elapsed_years = D(str(elapsed_days)) / D("365.25")

    s0_map = {st["stratum_id"]: st for st in s0["strata"]}
    delta_proj_total = D("0")
    non_co2_total = D("0")
    buffer_total = D("0")
    rme_values: List[float] = []
    stratum_deltas = []

    for st1 in s1["strata"]:
        if st1["buffer_pool_pct"] is None:
            raise HTTPException(status_code=422, detail=f"Stratum '{st1['stratum_code']}' has no stated buffer. None is assumed.")
        st0 = s0_map.get(st1["stratum_id"])
        if not st0 or st0["plot_count"] == 0 or st1["plot_count"] == 0:
            raise HTTPException(
                status_code=422,
                detail=f"Stratum '{st1['stratum_code']}' requires permanent sample plot data in BOTH t0 and t1 periods.",
            )
        area_d = D(str(st1["area_ha"]))
        delta_tc_ha = D(str(st1["mean_total_tc_ha"])) - D(str(st0["mean_total_tc_ha"]))
        delta_tco2e = delta_tc_ha * area_d * CO2_PER_C
        non_co2 = D(str(st1["annual_ch4_tco2e_ha_yr"])) * area_d * elapsed_years
        buf = max(D("0"), delta_tco2e) * (D(str(st1["buffer_pool_pct"])) / D("100"))

        delta_proj_total += delta_tco2e
        non_co2_total += non_co2
        buffer_total += buf
        if st1["rme_90_pct"] is not None:
            rme_values.append(float(st1["rme_90_pct"]))

        stratum_deltas.append({
            "stratum_code": st1["stratum_code"],
            "area_ha": st1["area_ha"],
            "t0_tc_ha": st0["mean_total_tc_ha"],
            "t1_tc_ha": st1["mean_total_tc_ha"],
            "delta_tco2e": str(_q4(delta_tco2e)),
            "non_co2_ch4_tco2e": str(_q4(non_co2)),
            "buffer_withheld_tco2e": str(_q4(buf)),
            "rme_90_pct": st1["rme_90_pct"],
            "vm0033_salinity_gate": st1["vm0033_salinity_gate"],
        })

    worst_rme = max(rme_values) if rme_values else None
    delta_base_d = D(str(max(0.0, delta_baseline_tco2e)))
    leakage_d = D(str(max(0.0, leakage_tco2e)))
    pre_unc = max(D("0"), delta_proj_total - delta_base_d - non_co2_total - leakage_d - buffer_total)

    # Verra precision deduction when 90% CI half-width RME exceeds 10%
    unc_discount_pct = D(str(max(0.0, worst_rme - 10.0))) if worst_rme is not None else D("0")
    unc_deduction = pre_unc * (unc_discount_pct / D("100"))
    net_draft = max(D("0"), pre_unc - unc_deduction)

    breakdown = {
        "crediting_basis": "EPOCH_REMOVAL_DELTA",
        "verification_status": "RESEARCH_ONLY_NOT_CREDITABLE",
        "elapsed_years": str(_q4(elapsed_years)),
        "worst_stratum_rme_90_pct": worst_rme,
        "verra_uncertainty_discount_pct": str(_q4(unc_discount_pct)),
        "strata": stratum_deltas,
    }

    rec = ForestryEpochDelta(
        organization_id=proj.organization_id,
        project_id=proj.id,
        baseline_period_id=p0.id,
        current_period_id=p1.id,
        methodology_code=proj.methodology_code,
        elapsed_years=float(_q4(elapsed_years)),
        delta_project_tco2e=float(_q6(delta_proj_total)),
        delta_baseline_tco2e=float(_q6(delta_base_d)),
        non_co2_emissions_tco2e=float(_q6(non_co2_total)),
        leakage_tco2e=float(_q6(leakage_d)),
        buffer_withheld_tco2e=float(_q6(buffer_total)),
        uncertainty_deduction_tco2e=float(_q6(unc_deduction)),
        net_draft_removals_tco2e=float(_q6(net_draft)),
        rme_90_pct=worst_rme,
        breakdown_json=json.dumps(breakdown, sort_keys=True),
        computed_by=user.sub,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def run_spatial_block_cv(
    plots_with_obs_pred: List[Dict[str, float]],
    block_deg: float = 0.05,
) -> Dict[str, Any]:
    """
    Spatial block cross-validation grouping plots into geographic tiles of size `block_deg` (~5.5 km at 0.05 deg)
    so nearby plots never leak between training and validation folds (Leave-One-Spatial-Block-Out).
    """
    if block_deg <= 0:
        raise ValueError("block_deg must be > 0")
    if len(plots_with_obs_pred) < 2:
        return {
            "status": "INSUFFICIENT_PLOTS",
            "block_count": len(plots_with_obs_pred),
            "leakage_free": True,
            "spatial_rmse_tc_ha": None,
            "spatial_bias_tc_ha": None,
        }

    blocks: Dict[Tuple[int, int], List[Dict[str, float]]] = {}
    for row in plots_with_obs_pred:
        key = (int(math.floor(row["lat"] / block_deg)), int(math.floor(row["lng"] / block_deg)))
        blocks.setdefault(key, []).append(row)

    if len(blocks) < 2:
        return {
            "status": "SINGLE_SPATIAL_BLOCK_ONLY",
            "block_count": len(blocks),
            "leakage_free": True,
            "detail": "All plots fall in a single spatial tile; expand field sampling across strata before spatial CV.",
            "spatial_rmse_tc_ha": None,
            "spatial_bias_tc_ha": None,
        }

    sq_errors: List[float] = []
    signed_errors: List[float] = []
    fold_reports = []
    for block_key, test_rows in sorted(blocks.items()):
        train_rows = [r for k, rows in blocks.items() if k != block_key for r in rows]
        # Simple linear calibration bias correction fit ONLY on out-of-block train_rows
        mean_train_res = sum(r["observed_tc_ha"] - r["predicted_tc_ha"] for r in train_rows) / len(train_rows)
        fold_sq = []
        for tr in test_rows:
            cal_pred = tr["predicted_tc_ha"] + mean_train_res
            err = cal_pred - tr["observed_tc_ha"]
            fold_sq.append(err ** 2)
            sq_errors.append(err ** 2)
            signed_errors.append(err)
        fold_reports.append({
            "block_tile": f"{block_key[0]},{block_key[1]}",
            "test_plot_count": len(test_rows),
            "train_plot_count": len(train_rows),
            "fold_rmse_tc_ha": round(math.sqrt(sum(fold_sq) / len(fold_sq)), 3),
        })

    rmse = math.sqrt(sum(sq_errors) / len(sq_errors))
    bias = sum(signed_errors) / len(signed_errors)
    return {
        "status": "COMPLETED",
        "block_deg": block_deg,
        "block_count": len(blocks),
        "plot_count": len(plots_with_obs_pred),
        "leakage_free": True,
        "spatial_rmse_tc_ha": round(rmse, 4),
        "spatial_bias_tc_ha": round(bias, 4),
        "folds": fold_reports,
    }
