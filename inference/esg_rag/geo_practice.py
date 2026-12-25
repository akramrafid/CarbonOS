"""
Evidence from the ground for rice fields, coast, biochar and solar: what was handed in and what is missing for a method.

No function here returns tonnes. A complete list means that a specialist can start, not that a reduction happened.
"""
import datetime as dt

MIN_READINGS, MAX_DAYS_BETWEEN, DRY_CM = 10, 7, -15.0  # own limits for a first look; the method and its field protocol decide
MAX_H_TO_CORG = 0.7  # VM0044 v1.2


def _day(v):
    return dt.date.fromisoformat(v) if isinstance(v, str) else v


def awd(entries, documents=0) -> dict:
    """
    One rice field over one season. `entries` are the contents of WATER_LEVEL records.
    A reading below ground needs a pipe in the soil; a photo or an image from space shows one moment of the surface.
    """
    readings = sorted(((_day(r["date"]), r["level_cm"]) for e in entries for r in e.get("readings", [])))
    seasons = [e.get("season") or {} for e in entries]
    first = lambda k: next((s[k] for s in seasons if s.get(k) is not None), None)
    have = {
        "SEASON_DATES": bool(first("start") and first("end")), "ESTABLISHMENT_DATE": bool(first("established")), "ESTABLISHMENT_METHOD": bool(first("method")),
        "WATER_READINGS": len(readings) >= MIN_READINGS, "CONTROLLED_IRRIGATION": first("irrigation_controlled") is True, "NITROGEN_INPUT": first("nitrogen_kg_ha") is not None,
        "ORGANIC_INPUT": first("organic_input_t_ha") is not None, "YIELD": first("yield_t_ha") is not None, "STRAW_USE": bool(first("straw")), "BASELINE_PRACTICE": bool(first("baseline_practice")),
        "SOIL_CARBON": first("soil_carbon_checked") is True, "DOCUMENTS": documents > 0}
    gaps = [(b[0] - a[0]).days for a, b in zip(readings, readings[1:])]
    if readings and first("start") and first("end"):
        gaps += [max((readings[0][0] - _day(first("start"))).days, 0), max((_day(first("end")) - readings[-1][0]).days, 0)]
    have["NO_LONG_GAPS"] = bool(gaps) and max(gaps) <= MAX_DAYS_BETWEEN
    dry = [d for d, v in readings if v <= DRY_CM]
    missing = [k for k, v in have.items() if not v]
    return {"status": "INSUFFICIENT_EVIDENCE" if missing else "READY_FOR_SPECIALIST", "missing": missing, "have": [k for k, v in have.items() if v], "readings": len(readings), "longest_gap_days": max(gaps) if gaps else None,
            "lowest_cm": min((v for _, v in readings), default=None), "readings_at_or_below_15_cm": len(dry), "methane": None, "methane_reason": "NOT_CALCULATED_HERE", "methodology": "VM0051 v1.1"}


def coast(entries) -> dict:
    """Restoration of a coast: planting, survival, salt and tide, as people recorded them."""
    planted = sum(e.get("planted") or 0 for e in entries)
    counted = [e for e in entries if e.get("survivors") is not None and e.get("counted_of")]
    have = {"PLANTING_RECORD": planted > 0, "SPECIES": any(e.get("species") for e in entries), "SURVIVAL_COUNT": bool(counted), "SALINITY": any(e.get("salinity_ppt") is not None for e in entries),
            "TIDE": any(e.get("tide") for e in entries), "SOIL_CORES": any(e.get("soil_cores") for e in entries), "HYDROLOGY": any(e.get("hydrology") for e in entries), "SEA_LEVEL_ASSESSMENT": any(e.get("sea_level_assessed") for e in entries)}
    missing = [k for k, v in have.items() if not v]
    return {"status": "INSUFFICIENT_EVIDENCE" if missing else "READY_FOR_SPECIALIST", "missing": missing, "have": [k for k, v in have.items() if v], "planted": planted,
            "survival_pct": round(100 * sum(e["survivors"] for e in counted) / sum(e["counted_of"] for e in counted), 1) if counted else None, "methodology": "VM0033 v2.1"}


BIOCHAR = ("feedstock_type", "feedstock_is_waste", "feedstock_wet_kg", "moisture_pct", "pyrolysis_method", "temperature_c", "gases_burned", "energy_input_kwh", "biochar_dry_kg", "organic_carbon_pct",
           "h_to_corg", "laboratory", "transport_km", "applied_kg", "applied_on", "applied_where", "produced_on", "lifecycle_boundary")


def biochar(batch) -> dict:
    """Which of the facts VM0044 needs are present. An image from space cannot supply any of them."""
    missing = [k.upper() for k in BIOCHAR if batch.get(k) in (None, "")]
    problems = []
    if batch.get("feedstock_is_waste") is False:
        problems.append("FEEDSTOCK_NOT_WASTE")
    if batch.get("h_to_corg") is not None and batch["h_to_corg"] > MAX_H_TO_CORG:
        problems.append("H_TO_CORG_ABOVE_LIMIT")
    if batch.get("feedstock_wet_kg") and batch.get("moisture_pct") is not None and batch.get("biochar_dry_kg") and batch["biochar_dry_kg"] >= batch["feedstock_wet_kg"] * (1 - batch["moisture_pct"] / 100):
        problems.append("MORE_BIOCHAR_THAN_FEEDSTOCK")
    if batch.get("applied_kg") and batch.get("biochar_dry_kg") and batch["applied_kg"] > batch["biochar_dry_kg"]:
        problems.append("MORE_APPLIED_THAN_MADE")
    if batch.get("applied_on") and batch.get("produced_on"):
        days = (_day(batch["applied_on"]) - _day(batch["produced_on"])).days
        if days < 0 or days > 365:
            problems.append("NOT_USED_WITHIN_A_YEAR")
    return {"status": "NOT_ELIGIBLE" if problems else "INSUFFICIENT_EVIDENCE" if missing else "READY_FOR_SPECIALIST", "missing": missing, "problems": problems, "removal_tco2e": None,
            "removal_reason": "NOT_CALCULATED_HERE", "methodology": "VM0044 v1.2"}
