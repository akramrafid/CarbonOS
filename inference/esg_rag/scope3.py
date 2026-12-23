"""
Scope 3 totals (GHG Protocol Corporate Value Chain Standard, categories 1-15). Pure functions, Decimal only.

This adds up what an organization has recorded and approved. It does not find missing activities, and it says so: every
category has a status, and a category without a record is NOT_RECORDED, which is not zero.

* Every record needs a factor with a source. Nothing is filled in, for Bangladesh or any other place.
* A record at a facility takes that facility's share on the record's dates, exactly like Scope 1 and 2. An
  organization-level record is taken in full; under equity share it must say how the share was applied.
* Operations inside the boundary are Scope 1 and 2. Categories 8, 13, 14 and 15 therefore reject such a facility.
  Category 15 uses the equity share of a facility outside the boundary (Scope 3 Standard, Box 5.1).
* Category 3 is derived from the approved fuel and energy records (Technical Guidance, formulas 3.1-3.3) when approved
  upstream or T&D factors exist. Those factors must exclude combustion, which is already Scope 1 or 2. What has no
  factor is listed as a gap. Recording category 3 by hand as well counts it twice and blocks.
"""
import datetime as dt
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple

from . import accounting as acc, uncertainty as unc

CATEGORIES: Dict[str, str] = {
    "cat_1_purchased_goods": "Category 1: Purchased goods and services",
    "cat_2_capital_goods": "Category 2: Capital goods",
    "cat_3_fuel_energy_related": "Category 3: Fuel- and energy-related activities (not in Scope 1 or 2)",
    "cat_4_upstream_transport": "Category 4: Upstream transportation and distribution",
    "cat_5_waste_generated": "Category 5: Waste generated in operations",
    "cat_6_business_travel": "Category 6: Business travel",
    "cat_7_employee_commuting": "Category 7: Employee commuting",
    "cat_8_upstream_leased_assets": "Category 8: Upstream leased assets",
    "cat_9_downstream_transport": "Category 9: Downstream transportation and distribution",
    "cat_10_processing_sold_products": "Category 10: Processing of sold products",
    "cat_11_use_sold_products": "Category 11: Use of sold products",
    "cat_12_eol_sold_products": "Category 12: End-of-life treatment of sold products",
    "cat_13_downstream_leased_assets": "Category 13: Downstream leased assets",
    "cat_14_franchises": "Category 14: Franchises",
    "cat_15_investments": "Category 15: Investments",
}
METHODS = ("supplier_specific", "hybrid", "average_data", "spend_based")
CAT3 = "cat_3_fuel_energy_related"
OUTSIDE_ONLY = ("cat_8_upstream_leased_assets", "cat_13_downstream_leased_assets", "cat_14_franchises",
                "cat_15_investments")
# activity type -> the value-chain factor kinds that category 3 needs for it
CAT3_NEEDS = {kind: ("upstream_energy", "td_loss") if scope == "2" else ("upstream_fuel",)
              for kind, (scope, _) in acc.ACTIVITY_TYPES.items() if kind != "refrigerant"}
ZERO = Decimal(0)


@dataclass(frozen=True)
class Record:
    id: str
    category: str
    method: str
    description: str
    quantity: Decimal
    unit: str
    start: dt.date
    end: dt.date
    factor_value: Optional[Decimal] = None  # kg CO2e per `unit`, typed in with its source
    factor_source: str = ""
    factor_id: Optional[str] = None  # or an approved factor of the register
    facility_id: Optional[str] = None
    uncertainty_pct: Optional[Decimal] = None
    gwp_basis: Optional[str] = None
    share_note: Optional[str] = None  # organization-level record under equity share: how the share was applied
    source_ref: Optional[str] = None  # invoice, ticket or report the quantity comes from


def duplicate_key(r) -> Tuple:
    """Records with one key and overlapping dates describe the same activity."""
    return (r.category, r.facility_id or "", acc.instrument_ref_key(r.description or ""),
            acc.instrument_ref_key(r.source_ref or ""))


def _share(r: Record, facilities, boundary_method, ownership):
    """(share, error code, detail). A share of 0 leaves the record out, with the reason in `detail`."""
    if r.facility_id is None:
        if boundary_method == "equity_share" and not (r.share_note or "").strip():
            return None, "SCOPE3_SHARE_NOT_STATED", ("The report uses equity share and this record names no facility: "
                                                     "name one, or state how the share was applied")
        return Decimal(1), None, ""
    fac = facilities.get(r.facility_id)
    if fac is None:
        return None, "UNKNOWN_FACILITY", r.facility_id
    probe = acc.Activity(r.id, r.facility_id, "electricity", ZERO, "kWh", r.start, r.end)
    share, err, detail = acc.activity_inclusion_share(probe, fac, boundary_method, ownership)
    if err:
        return None, err, detail
    if r.category not in OUTSIDE_ONLY:
        return share, None, "" if share else f"Facility outside {boundary_method} boundary"
    if share:
        return None, "SCOPE3_FACILITY_INSIDE_BOUNDARY", ("This facility is in the organizational boundary, so its "
                                                         "emissions are Scope 1 and 2, not this category")
    if r.category == "cat_15_investments":
        share, err, detail = acc.activity_inclusion_share(probe, fac, "equity_share", ownership)
        return share, err, detail or ("" if share else "No equity in this facility on the record's dates")
    return Decimal(1), None, ""


def _factor(r: Record, factors: Dict[str, acc.Factor], gwp_basis: str):
    """(kg per record unit, error source, %, reference, error code, detail)"""
    if r.factor_id:
        f = factors.get(r.factor_id)
        if f is None or f.retired:
            return None, None, None, None, "SELECTED_FACTOR_NOT_APPROVED", f"Factor {r.factor_id} is not approved now"
        if f.method != "scope3" or f.kind != "scope3_activity":
            return None, None, None, None, "SELECTED_FACTOR_NOT_APPLICABLE", "Not a factor for Scope 3 records"
        if r.start < f.valid_from or (f.valid_to is not None and r.end > f.valid_to):
            return None, None, None, None, "SELECTED_FACTOR_NOT_APPLICABLE", (
                f"{f.family} v{f.version} is valid from {f.valid_from} to {f.valid_to or 'now'}")
        if f.gwp_basis != gwp_basis:
            return None, None, None, None, "MIXED_GWP_BASIS", f"{f.gwp_basis}; the report uses {gwp_basis}"
        try:
            scale = acc.convert(Decimal(1), r.unit, f.unit)
        except acc.UnitError as e:
            return None, None, None, None, "SCOPE3_UNIT_MISMATCH", str(e)
        return (f.kgco2e_per_unit * scale, f"factor:{f.family}", f.uncertainty_pct, f"{f.family} v{f.version}", None, "")
    if r.factor_value is None or not (r.factor_source or "").strip():
        return None, None, None, None, "MISSING_SCOPE3_FACTOR", "The record needs a factor and its source"
    if r.gwp_basis and r.gwp_basis != gwp_basis:
        return None, None, None, None, "MIXED_GWP_BASIS", f"{r.gwp_basis}; the report uses {gwp_basis}"
    value = Decimal(r.factor_value)
    # Records that repeat a typed factor repeat its error, so the stated uncertainty is taken as shared.
    key = f"scope3_factor:{acc.instrument_ref_key(r.factor_source)}/{value.normalize()}/{r.unit}"
    return value, key, r.uncertainty_pct, r.factor_source, None, ""


def _category3(activities, facilities, factors, boundary_method, ownership, gwp_basis, line, exception):
    """Category 3 lines from Scope 1 and 2 records, and the energy for which no approved factor exists."""
    gaps = defaultdict(lambda: ZERO)
    chain = [f for f in factors if f.method == "scope3" and f.kind != "scope3_activity"]
    own_meters = {(a.facility_id, a.meter_ref) for a in activities if a.activity_type in acc.OWN_SUPPLY_TYPES and a.meter_ref}
    for a in sorted(activities, key=lambda x: x.id):
        fac = facilities.get(a.facility_id)
        if a.activity_type not in CAT3_NEEDS or fac is None:
            continue
        share = acc.activity_inclusion_share(a, fac, boundary_method, ownership)[0]
        own = a.activity_type == "electricity" and (a.generator_ref or (a.facility_id, a.meter_ref) in own_meters)
        if not share or own or not a.quantity:
            continue
        for kind in CAT3_NEEDS[a.activity_type]:
            pieces, err = acc.factor_pieces(a, fac.region, "scope3", [f for f in chain if f.kind == kind], None)
            if err in acc.NO_FACTOR:
                gaps[a.activity_type, kind, a.unit] += a.quantity * share
                continue
            if err:
                exception(err, a.id, f"Category 3, {kind} for {a.activity_type}")
                continue
            for seg, f in pieces:
                if f.gwp_basis != gwp_basis:
                    exception("MIXED_GWP_BASIS", a.id, f"{f.family}: {f.gwp_basis}; the report uses {gwp_basis}")
                    continue
                qty, _, err = acc.factor_quantity(seg, f)
                if err:
                    exception(err, a.id, f"Category 3, {kind}")
                    continue
                kg = (qty * f.kgco2e_per_unit * share).quantize(acc.KG_PRECISION, rounding=ROUND_HALF_UP)
                pct, basis = acc.activity_uncertainty(a)
                sources = [(f"activity:{a.id}", "activity_data", pct, basis),
                           (f"factor:{f.family}", "emission_factor", f.uncertainty_pct,
                            "not known" if f.uncertainty_pct is None else f"approved factor {f.family} v{f.version}")]
                if qty is not seg.quantity and a.heating_value:
                    hv = a.heating_value
                    sources.append((f"heating_value:{acc.instrument_ref_key(hv.source)}", "heating_value",
                                    hv.uncertainty_pct, hv.source))
                line(category=CAT3, record_id=None, activity_id=a.id, facility_id=a.facility_id, method="average_data",
                     quantity=qty, unit=f.unit, factor_id=f.id, factor_value=f.kgco2e_per_unit,
                     factor_ref=f"{f.family} v{f.version} ({kind})", share=share, kg=kg, sources=sources)
    return [{"activity_type": t, "factor_kind": k, "quantity": q, "unit": u} for (t, k, u), q in sorted(gaps.items())]


def calculate(records: List[Record], activities: List[acc.Activity], facilities: Dict[str, acc.Facility],
              factors: List[acc.Factor], boundary_method: str, gwp_basis: str,
              ownership: Tuple[acc.FacilityOwnershipPeriod, ...] = (),
              pending: Dict[str, int] = {}, excluded: Dict[str, int] = {}) -> Dict[str, object]:
    """Totals of APPROVED records and derived category 3. `pending` and `excluded` count other records per category."""
    lines: List[dict] = []
    exceptions: List[dict] = []
    outside: List[dict] = []

    def exception(code, record_id, detail, blocking=True):
        exceptions.append({"code": code, "record_id": record_id, "scope": "3", "blocking": blocking, "detail": detail})

    def line(kg, sources, share, quantity, unit, factor_value, **rest):
        built = []
        for key, kind, pct, basis in sources:
            try:
                built.append(unc.source(key, kind, kg, pct, basis))
            except unc.UncertaintyError as e:
                exception("INVALID_UNCERTAINTY", rest["record_id"] or rest["activity_id"], f"{key}: {e}")
                built.append(unc.source(key, kind, kg, None, basis))
        lines.append({**rest, "quantity": quantity, "unit": unit, "factor_value": factor_value, "inclusion_share": share,
                      "emissions_kg": kg, "uncertainty_sources": built,
                      "formula": f"{quantity} {unit} × {factor_value} kgCO2e/{unit} × {share} share = {kg} kgCO2e"})

    by_id = {f.id: f for f in factors}
    seen = defaultdict(list)
    for r in sorted(records, key=lambda x: (x.category, x.id)):
        if r.category not in CATEGORIES or r.method not in METHODS:
            exception("UNKNOWN_SCOPE3_CATEGORY" if r.category not in CATEGORIES else "UNKNOWN_SCOPE3_METHOD", r.id,
                      f"{r.category} / {r.method}")
            continue
        twin = next((o for o in seen[duplicate_key(r)] if o.start <= r.end and r.start <= o.end), None)
        seen[duplicate_key(r)].append(r)
        if twin:
            exception("DUPLICATE_SCOPE3_RECORD", r.id, f"Same activity, facility, source and dates as {twin.id}")
            continue
        share, err, detail = _share(r, facilities, boundary_method, ownership)
        if err:
            exception(err, r.id, detail)
            continue
        if not share:
            outside.append({"record_id": r.id, "category": r.category, "facility_id": r.facility_id, "reason": detail})
            continue
        value, key, pct, ref, err, detail = _factor(r, by_id, gwp_basis)
        if err:
            exception(err, r.id, detail)
            continue
        if not r.factor_id and not r.gwp_basis:
            exception("SCOPE3_GWP_BASIS_NOT_STATED", r.id, f"The factor's GWP basis is not stated; the report uses "
                                                           f"{gwp_basis}", blocking=False)
        sources = [(key, "emission_factor" if r.factor_id else "scope3_record", pct,
                    "not known" if pct is None else ref)]
        if r.factor_id:  # the record's own figure is then about its quantity only
            sources.append((f"activity:{r.id}", "activity_data", r.uncertainty_pct,
                            "not known" if r.uncertainty_pct is None else "stated on the record"))
        kg = (Decimal(r.quantity) * value * share).quantize(acc.KG_PRECISION, rounding=ROUND_HALF_UP)
        line(category=r.category, record_id=r.id, activity_id=None, facility_id=r.facility_id, method=r.method,
             quantity=Decimal(r.quantity), unit=r.unit, factor_id=r.factor_id, factor_value=value, factor_ref=ref,
             share=share, kg=kg, sources=sources)

    gaps = _category3(activities, facilities, factors, boundary_method, ownership, gwp_basis, line, exception)
    in_cat3 = [l for l in lines if l["category"] == CAT3]
    derived3 = [l for l in in_cat3 if l["record_id"] is None]
    if derived3 and len(derived3) < len(in_cat3):
        exception("CATEGORY3_COUNTED_TWICE", next(l["record_id"] for l in in_cat3 if l["record_id"]),
                  "Category 3 is calculated from the approved fuel and energy records; exclude the record entered by hand")

    total = sum((l["emissions_kg"] for l in lines), ZERO)
    correlations = acc.factor_correlations(factors)
    spread = lambda rows: unc.propagate([(l["emissions_kg"], l["uncertainty_sources"]) for l in rows], correlations)
    categories = []
    for name, title in CATEGORIES.items():
        rows = [l for l in lines if l["category"] == name]
        waiting, left_out = pending.get(name, 0), excluded.get(name, 0)
        partial = waiting or left_out or (derived3 and name == CAT3 and gaps)
        categories.append({
            "category": name, "title": title, "approved": len(rows), "pending": waiting, "excluded": left_out,
            "status": ("PARTIAL" if partial else "CALCULATED") if rows else
                      "PENDING" if waiting else "EXCLUDED" if left_out else "NOT_RECORDED",
            "emissions_kg": sum((l["emissions_kg"] for l in rows), ZERO) if rows else None,
            "uncertainty": spread(rows) if rows else None,
        })
    by_method, by_facility = defaultdict(lambda: ZERO), defaultdict(lambda: ZERO)
    for l in lines:
        by_method[l["method"]] += l["emissions_kg"]
        by_facility[l["facility_id"] or "organization"] += l["emissions_kg"]
    return {
        "status": "INCLUDED" if lines else "NOT_INCLUDED",
        "total_kg": total if lines else None,
        "categories": categories,
        "by_method_kg": dict(by_method),
        "by_facility_kg": dict(by_facility),
        "supplier_specific_share_pct": acc._pct(by_method["supplier_specific"] / total * 100) if total else None,
        "category3": {"derived": bool(derived3), "gaps": gaps},
        "outside_boundary": outside,
        "uncertainty": spread(lines) if lines else None,
        "exceptions": exceptions,
        "blocking": any(e["blocking"] for e in exceptions),
        "lines": lines,
    }


def combined_uncertainty(result: acc.Result, scope3: Dict[str, object]) -> Dict[str, object]:
    """Scope 1 + Scope 2 (location-based) + Scope 3 in one propagation, so an error they share is counted once."""
    rows = [(l.emissions_kg, l.details["uncertainty_sources"]) for l in result.lines if l.method != "market"]
    rows += [(l["emissions_kg"], l["uncertainty_sources"]) for l in scope3["lines"]]
    parts = {"scope1": result.scope1_kg, "scope2_location": result.scope2_location_kg, "scope3": scope3["total_kg"]}
    out = unc.propagate(rows, result.correlations)
    return {"approach": unc.APPROACH, "scopes_included": [k for k, v in parts.items() if v],
            "combined_uncertainty_pct": out["uncertainty_pct"], **out}
