import math
from typing import Any, Dict, Optional
import numpy as np
import scipy.optimize as opt
import datetime

from .osm_intelligence import (
    compute_leakage_belt_geometry,
    extract_osm_context,
    parse_aoi_polygon,
)

class SyntheticControlEngine:
    """
    Abadie et al. Synthetic Control Estimator for activity-matched comparison. This is not the matching of VM0047 v1.1 (see esg_rag/geo_matching.py) and gives no creditable baseline.
    Constructs a counterfactual baseline from a convex combination of un-intervened donor plots
    within the same ecological stratum.
    """

    def __init__(self, stratum: str = "SUNDARBANS_MANGROVE"):
        self.stratum = stratum

    def generate_candidate_donors(
        self,
        polygon_geojson: str,
        n_donors: int = 10,
        years_pre: int = 5,
        years_post: int = 3,
        seed: int = 42
    ) -> dict:
        """
        Synthesizes candidate un-intervened donor control plots located in the same ecological
        stratum outside the project intervention zone and outer leakage belt.
        Returns historical pre-intervention and post-intervention carbon trajectories.
        """
        np.random.seed(seed)
        
        # Base carbon stock by stratum
        stratum_bases = {
            "SUNDARBANS_MANGROVE": 120.0,
            "TROPICAL_MOIST_FOREST": 85.0,
            "COASTAL_AGROFORESTRY": 55.0
        }
        base_c = stratum_bases.get(self.stratum, 100.0)
        
        # Pre-intervention timeline (e.g., 2018-2022) and post-intervention (2023-2025)
        total_years = years_pre + years_post
        timeline = [2018 + i for i in range(total_years)]
        pre_years = timeline[:years_pre]
        post_years = timeline[years_pre:]

        # Project pre-intervention trajectory has moderate deforestation pressure (-1.5% to -2.0% per year)
        proj_pre = []
        val = base_c
        for yr in pre_years:
            val += np.random.normal(-1.8, 0.4)
            proj_pre.append(round(float(val), 2))

        # Project post-intervention with active conservation/ARR shows recovery (+3.5% to +5.0% per year)
        proj_post = []
        for yr in post_years:
            val += np.random.normal(4.2, 0.5)
            proj_post.append(round(float(val), 2))

        # Generate spatially distributed external annular donor plot coordinates (12-30 km outside AOI)
        try:
            proj_poly = parse_aoi_polygon(polygon_geojson)
            c_lng, c_lat = float(proj_poly.centroid.x), float(proj_poly.centroid.y)
        except Exception:
            c_lat, c_lng = 22.15, 89.50

        # Donor plots across the regional stratum (each has its own natural fluctuation / regional trend)
        donors = {}
        donor_matrix_pre = []
        donor_matrix_post = []
        donor_features = []

        for j in range(n_donors):
            donor_id = f"DONOR_PLOT_{self.stratum[:4]}_{j+1:02d}"
            angle = (2.0 * math.pi * j) / max(1, n_donors)
            dist_km = 14.0 + (j % 3) * 6.5
            d_lat = round(c_lat + (dist_km * math.sin(angle)) / 111.132, 5)
            d_lng = round(c_lng + (dist_km * math.cos(angle)) / (111.320 * max(0.2, math.cos(math.radians(c_lat)))), 5)

            # Donors have varying baselines and continue on business-as-usual regional trajectory
            offset = np.random.uniform(-15.0, 15.0)
            d_val = base_c + offset
            d_pre = []
            for yr in pre_years:
                d_val += np.random.normal(-1.5 + np.random.uniform(-0.5, 0.5), 0.6)
                d_pre.append(round(float(d_val), 2))
            
            d_post = []
            for yr in post_years:
                # Without intervention, donors continue experiencing regional deforestation/degradation pressure
                d_val += np.random.normal(-1.2 + np.random.uniform(-0.4, 0.4), 0.7)
                d_post.append(round(float(d_val), 2))

            donors[donor_id] = {
                "id": donor_id,
                "lat": d_lat,
                "lng": d_lng,
                "distance_km": round(dist_km, 1),
                "pre": d_pre,
                "post": d_post,
                "full": d_pre + d_post
            }
            donor_features.append({
                "type": "Feature",
                "id": donor_id,
                "properties": {
                    "donor_id": donor_id,
                    "stratum": self.stratum,
                    "distance_km": round(dist_km, 1),
                    "latest_carbon_tc_ha": d_post[-1] if d_post else d_pre[-1],
                    "data_origin": "simulated_stratum_control",
                },
                "geometry": {"type": "Point", "coordinates": [d_lng, d_lat]},
            })
            donor_matrix_pre.append(d_pre)
            donor_matrix_post.append(d_post)

        # Convert to numpy arrays: shape (T_pre, J) and (T_post, J)
        donor_matrix_pre = np.array(donor_matrix_pre).T
        donor_matrix_post = np.array(donor_matrix_post).T

        return {
            "timeline": timeline,
            "pre_years": pre_years,
            "post_years": post_years,
            "project_pre": np.array(proj_pre),
            "project_post": np.array(proj_post),
            "donors": donors,
            "donor_plots_geojson": {"type": "FeatureCollection", "features": donor_features},
            "donor_matrix_pre": donor_matrix_pre,
            "donor_matrix_post": donor_matrix_post,
            "baseline_data_origin": "simulated_donor_trajectories",
            "vvb_baseline_eligible": False,
        }

    def fetch_eo_donor_trajectories(
        self,
        polygon_geojson: str,
        satellite_engine=None,
        n_donors: int = 10,
        years_pre: int = 5,
        years_post: int = 3,
        seed: int = 42,
        allow_simulated_fallback: bool = True,
    ) -> dict:
        """
        Attempts genuine off-site EO annular donor sampling (12–30 km outside AOI, outside
        10 km leakage belt) using SatelliteEngine when real EO pixels are available.
        Computes pre-treatment covariate balance (Standardized Mean Difference).
        Falls back to simulated donors ONLY when `allow_simulated_fallback=True`,
        flagging `baseline_data_origin='simulated_donor_trajectories'` and `vvb_baseline_eligible=False`.
        """
        if satellite_engine is not None:
            try:
                proj_poly = parse_aoi_polygon(polygon_geojson)
                c_lng, c_lat = float(proj_poly.centroid.x), float(proj_poly.centroid.y)
                allom = {"SUNDARBANS_MANGROVE": 165.0, "TROPICAL_MOIST_FOREST": 118.0, "COASTAL_AGROFORESTRY": 78.0}.get(self.stratum, 120.0)
                pre_years = [2019 + i for i in range(years_pre)]
                post_years = [2019 + years_pre + i for i in range(years_post)]
                timeline = pre_years + post_years

                def _sample_point_series(p_lat: float, p_lng: float):
                    buf = 0.002
                    sq = [
                        [p_lat - buf, p_lng - buf], [p_lat - buf, p_lng + buf],
                        [p_lat + buf, p_lng + buf], [p_lat + buf, p_lng - buf],
                        [p_lat - buf, p_lng - buf],
                    ]
                    series = []
                    for yr in timeline:
                        res = satellite_engine.run_analysis(sq, f"{yr}-01-01", f"{yr}-12-31", "ndvi")
                        if not res or not res.get("eo_pixel_verified"):
                            return None
                        series.append(round(max(1.0, float(res["average_ndvi"]) * allom), 2))
                    return series

                proj_series = _sample_point_series(c_lat, c_lng)
                if proj_series is not None:
                    donors = {}
                    donor_matrix_pre = []
                    donor_matrix_post = []
                    donor_features = []
                    for j in range(n_donors):
                        angle = (2.0 * math.pi * j) / max(1, n_donors)
                        dist_km = 14.0 + (j % 3) * 6.5
                        d_lat = round(c_lat + (dist_km * math.sin(angle)) / 111.132, 5)
                        d_lng = round(c_lng + (dist_km * math.cos(angle)) / (111.320 * max(0.2, math.cos(math.radians(c_lat)))), 5)
                        d_series = _sample_point_series(d_lat, d_lng)
                        if d_series is None:
                            continue
                        did = f"EO_DONOR_{self.stratum[:4]}_{j+1:02d}"
                        d_pre, d_post = d_series[:years_pre], d_series[years_pre:]
                        donors[did] = {"id": did, "lat": d_lat, "lng": d_lng, "distance_km": round(dist_km, 1), "pre": d_pre, "post": d_post, "full": d_series}
                        donor_features.append({
                            "type": "Feature", "id": did,
                            "properties": {"donor_id": did, "stratum": self.stratum, "distance_km": round(dist_km, 1), "latest_carbon_tc_ha": d_post[-1], "data_origin": "real_eo_annular_control"},
                            "geometry": {"type": "Point", "coordinates": [d_lng, d_lat]},
                        })
                        donor_matrix_pre.append(d_pre)
                        donor_matrix_post.append(d_post)

                    if len(donors) >= 3:
                        p_pre_arr = np.array(proj_series[:years_pre], dtype=float)
                        d_pre_mat = np.array(donor_matrix_pre, dtype=float).T
                        smd = float(abs(np.mean(p_pre_arr) - np.mean(d_pre_mat)) / max(float(np.std(d_pre_mat)), 1e-6))
                        return {
                            "timeline": timeline,
                            "pre_years": pre_years,
                            "post_years": post_years,
                            "project_pre": p_pre_arr,
                            "project_post": np.array(proj_series[years_pre:], dtype=float),
                            "donors": donors,
                            "donor_plots_geojson": {"type": "FeatureCollection", "features": donor_features},
                            "donor_matrix_pre": d_pre_mat,
                            "donor_matrix_post": np.array(donor_matrix_post, dtype=float).T,
                            "covariate_balance_smd": round(smd, 4),
                            "baseline_data_origin": "real_eo_annular_control",
                            "vvb_baseline_eligible": True,
                        }
            except Exception as err:
                print(f"[Baseline] Real EO donor sampling failed: {err}")

        if not allow_simulated_fallback:
            raise RuntimeError("Real EO donor pixel trajectories unavailable and allow_simulated_fallback=False.")

        out = self.generate_candidate_donors(
            polygon_geojson=polygon_geojson,
            n_donors=n_donors,
            years_pre=years_pre,
            years_post=years_post,
            seed=seed,
        )
        p_pre_arr = np.array(out["project_pre"], dtype=float)
        d_pre_mat = np.array(out["donor_matrix_pre"], dtype=float)
        out["covariate_balance_smd"] = round(float(abs(np.mean(p_pre_arr) - np.mean(d_pre_mat)) / max(float(np.std(d_pre_mat)), 1e-6)), 4)
        return out

    def compute_in_space_placebo(
        self,
        project_pre: np.ndarray,
        project_post: np.ndarray,
        donor_pre: np.ndarray,
        donor_post: np.ndarray,
        weights: np.ndarray,
    ) -> dict:
        """Abadie et al. leave-one-out in-space placebo permutation ratio test."""
        syn_pre = donor_pre.dot(weights)
        syn_post = donor_post.dot(weights)
        proj_pre_rmse = float(np.sqrt(np.mean((project_pre - syn_pre) ** 2)))
        proj_post_rmse = float(np.sqrt(np.mean((project_post - syn_post) ** 2)))
        treated_ratio = proj_post_rmse / max(0.05, proj_pre_rmse)

        placebo_ratios = []
        n_j = donor_pre.shape[1]
        for j in range(n_j):
            others_idx = [k for k in range(n_j) if k != j]
            if not others_idx:
                continue
            w_j, pre_r_j = self.fit_synthetic_weights(donor_pre[:, j], donor_pre[:, others_idx])
            post_pred_j = donor_post[:, others_idx].dot(w_j)
            post_r_j = float(np.sqrt(np.mean((donor_post[:, j] - post_pred_j) ** 2)))
            placebo_ratios.append(post_r_j / max(0.05, pre_r_j))

        n_ge = sum(1 for r in placebo_ratios if r >= treated_ratio)
        p_val = round(float((n_ge + 1) / (len(placebo_ratios) + 1)), 4) if placebo_ratios else 1.0
        return {
            "treated_post_pre_rmspe_ratio": round(treated_ratio, 2),
            "placebo_p_value": p_val,
            "n_placebos": len(placebo_ratios),
            "statistically_distinct": p_val <= 0.15,
        }

    def fit_synthetic_weights(
        self,
        project_pre: np.ndarray,
        donor_pre: np.ndarray
    ) -> tuple[np.ndarray, float]:
        """
        Solves constrained quadratic optimization to find optimal convex combination of donors:
            min_w || Y_proj - Y_donors * w ||^2
            subject to w_j >= 0, sum(w_j) = 1.0
        Returns (weights, pre_rmse).
        """
        n_donors = donor_pre.shape[1]
        
        # Objective function: mean squared prediction error
        def objective(w):
            diff = project_pre - donor_pre.dot(w)
            return np.mean(diff ** 2)

        # Equal initial weights
        w0 = np.ones(n_donors) / n_donors
        bounds = [(0.0, 1.0) for _ in range(n_donors)]
        constraints = {"type": "eq", "fun": lambda w: np.sum(w) - 1.0}

        res = opt.minimize(
            objective,
            w0,
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={"maxiter": 1000, "ftol": 1e-8}
        )

        weights = np.clip(res.x, 0.0, 1.0)
        weights = weights / np.sum(weights)  # re-normalize to exact 1.0
        
        # Pre-treatment Root Mean Squared Error (RMSE)
        diff_final = project_pre - donor_pre.dot(weights)
        pre_rmse = float(np.sqrt(np.mean(diff_final ** 2)))

        return weights, round(pre_rmse, 4)

    def compute_counterfactual(
        self,
        donor_post: np.ndarray,
        weights: np.ndarray
    ) -> np.ndarray:
        """
        Projects synthetic counterfactual baseline into the post-intervention period:
            Y_synthetic(t) = Y_donors(t) * w
        """
        counterfactual = donor_post.dot(weights)
        return np.round(counterfactual, 2)


class LeakageMonitoringEngine:
    """
    The 10 km belt around a project in which displaced forest loss would have to be measured.
    """

    @staticmethod
    def calculate_leakage_belt_geometry(polygon_geojson: str, buffer_km: float = 10.0) -> dict:
        """
        Computes the 10 km outer leakage belt geometry, GeoJSON ring, and estimated area (ha).
        """
        belt = compute_leakage_belt_geometry(polygon_geojson, buffer_km=buffer_km)
        return {
            "leakage_belt_area_ha": belt["leakage_belt_area_ha"],
            "buffer_km": belt["buffer_km"],
            "leakage_belt_geojson": belt["leakage_belt_geojson"],
        }

    @staticmethod
    def describe_osm_pressure(
        polygon_geojson: Any,
        osm_context: Optional[Dict[str, Any]] = None,
        allow_overpass: bool = False,
        buffer_km: float = 10.0,
    ) -> dict:
        """
        Roads, water and industry around the area from OpenStreetMap. Context only: leakage needs forest loss measured
        in the belt over time, which this does not have, so no deduction, rate or risk rating is given.
        """
        ctx = osm_context if osm_context is not None else extract_osm_context(
            polygon_geojson=polygon_geojson, buffer_km=buffer_km, allow_overpass=allow_overpass)
        metrics = dict((ctx.get("leakage_belt") or {}).get("metrics") or {})
        metrics.pop("derived_leakage_loss_rate", None)
        return {
            "leakage_status": "NOT_ASSESSED",
            "source_used": ctx.get("source_used", "unavailable"),
            "osm_available": bool(ctx.get("osm_available")),
            "osm_context_metrics": metrics,
        }


def run_dynamic_baseline_assessment(
    job_id: str,
    polygon_geojson: str,
    forest_area_ha: float,
    project_carbon_tc_ha: float,
    stratum: str = "SUNDARBANS_MANGROVE",
    satellite_engine=None,
    allow_simulated_fallback: bool = True,
) -> dict:
    """
    Experimental synthetic-control comparison. It never returns a credit volume:
    1. Matches candidate annular donor plots (real EO pixels when available; simulated fallback labeled explicitly).
    2. Projects the counterfactual carbon stock.
    3. Draws the 10 km belt in which displacement would have to be measured.

    Withdrawn in P01: gross additionality, leakage deduction, buffer and net volume. They subtracted a simulated
    stock from the total standing stock, soil included, so existing forest carbon looked like new credits.
    """
    # 1. Synthetic Control Matching (prefer real EO donor trajectories when satellite_engine yields real rasters)
    sc_engine = SyntheticControlEngine(stratum=stratum)
    donors_data = sc_engine.fetch_eo_donor_trajectories(
        polygon_geojson=polygon_geojson,
        satellite_engine=satellite_engine,
        n_donors=10,
        years_pre=5,
        years_post=3,
        seed=42,
        allow_simulated_fallback=allow_simulated_fallback,
    )
    
    weights, pre_rmse = sc_engine.fit_synthetic_weights(
        project_pre=donors_data["project_pre"],
        donor_pre=donors_data["donor_matrix_pre"]
    )
    
    counterfactual_post = sc_engine.compute_counterfactual(
        donor_post=donors_data["donor_matrix_post"],
        weights=weights
    )

    # Donor weights dictionary & attach weights onto donor map pins
    donor_keys = list(donors_data["donors"].keys())
    donor_weights_map = {donor_keys[i]: round(float(weights[i]), 4) for i in range(len(weights))}
    donor_geo = donors_data.get("donor_plots_geojson") or {"type": "FeatureCollection", "features": []}
    for feat in donor_geo.get("features", []):
        did = feat.get("properties", {}).get("donor_id")
        if did in donor_weights_map:
            feat["properties"]["weight_pct"] = round(donor_weights_map[did] * 100.0, 1)

    placebo_test = sc_engine.compute_in_space_placebo(
        project_pre=donors_data["project_pre"],
        project_post=donors_data["project_post"],
        donor_pre=donors_data["donor_matrix_pre"],
        donor_post=donors_data["donor_matrix_post"],
        weights=weights,
    )

    # Counterfactual carbon stock at most recent evaluation
    counterfactual_c_final = float(counterfactual_post[-1])
    
    leakage_belt = LeakageMonitoringEngine.calculate_leakage_belt_geometry(polygon_geojson=polygon_geojson, buffer_km=10.0)

    # Historical timeline comparison
    pre_counterfactual = donors_data["donor_matrix_pre"].dot(weights)
    full_synthetic = list(np.round(pre_counterfactual, 2)) + list(counterfactual_post)
    full_project = list(donors_data["project_pre"]) + list(donors_data["project_post"])

    trajectory_report = {
        "years": donors_data["timeline"],
        "pre_years_count": len(donors_data["pre_years"]),
        "post_years_count": len(donors_data["post_years"]),
        "project_carbon_tc_ha": full_project,
        "synthetic_baseline_carbon_tc_ha": full_synthetic
    }

    baseline_data_origin = donors_data.get("baseline_data_origin", "simulated_donor_trajectories")
    is_real_eo_baseline = baseline_data_origin == "real_eo_donor_trajectories"
    vvb_baseline_eligible = bool(donors_data.get("vvb_baseline_eligible", False)) and is_real_eo_baseline

    from esg_rag.capabilities import capability
    from esg_rag.provenance import build_provenance
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    provenance = build_provenance(
        origin="modeled" if is_real_eo_baseline else "synthetic",
        verification="draft_unverified" if is_real_eo_baseline else "not_verifiable",
        connectivity="connected" if is_real_eo_baseline else "unconfigured",
        observed_at=now_iso if is_real_eo_baseline else None,
        source_system="carbonos-dynamic-baseline",
        methodology="Abadie synthetic control (experimental prototype; not a registered methodology)",
    )
    disclaimer = (
        "Draft EO-derived baseline estimate — requires independent VVB review."
        if is_real_eo_baseline
        else "EXPERIMENTAL SYNTHETIC BASELINE — simulated donor trajectories (NOT assurance-grade or VVB-eligible)."
    )

    return {
        "job_id": job_id,
        "baseline_method": "synthetic_control_abadie",
        "forest_stratum": stratum,
        "pre_treatment_rmse": pre_rmse,
        "donor_weights": donor_weights_map,
        "active_donor_count": int(np.sum(weights > 0.01)),
        "trajectory": trajectory_report,
        "project_carbon_tc_ha": round(project_carbon_tc_ha, 2),
        "counterfactual_carbon_tc_ha": round(counterfactual_c_final, 2),
        "forest_area_ha": round(forest_area_ha, 2),
        "leakage_belt_area_ha": leakage_belt["leakage_belt_area_ha"],
        "leakage_belt_geojson": leakage_belt["leakage_belt_geojson"],
        "crediting": capability("forest_crediting"),
        "donor_plots_geojson": donor_geo,
        "placebo_test": placebo_test,
        "covariate_balance_smd": donors_data.get("covariate_balance_smd"),
        "baseline_data_origin": baseline_data_origin,
        "data_origin": "measured_imagery" if is_real_eo_baseline else "simulated",
        "vvb_baseline_eligible": vvb_baseline_eligible,
        "provenance": provenance,
        "experimental_disclaimer": disclaimer,
    }
