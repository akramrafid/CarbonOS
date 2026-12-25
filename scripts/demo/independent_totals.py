#!/usr/bin/env python3
"""
Second calculation of the demonstration totals, written separately from CarbonOS.

It imports nothing from CarbonOS and reads only the input data (quantities, dates, states) from fixture.json.
Every factor and warming potential below is written out here with its source, not read from CarbonOS or the fixture.
It uses exact fractions and rounds once, at the end. CarbonOS rounds every line to 0.000001 kg, so the two may differ
by the sum of those roundings: the accepted difference is 0.001 kg (one gram) per total.
The ± figures are worked out here as well: errors that several records share are added first, then all are combined.

  python scripts/demo/independent_totals.py            print the totals
  python scripts/demo/independent_totals.py --check    compare with expected_totals.json
  python scripts/demo/independent_totals.py --write    write expected_totals.json
"""
import json
import math
import sys
from fractions import Fraction as F
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[2] / "inference/esg_rag/demo_fixture"
EXPECTED = FIXTURE / "expected_totals.json"

# 100-year warming potentials: IPCC AR6 WG1, Table 7.15 (CH4 fossil, N2O) and Table 7.SM.7 (HFCs)
CH4_FOSSIL, N2O = F("29.8"), F(273)
HFC134A, HFC32, HFC125 = F(1530), F(771), F(3740)
REFRIGERANT = {"R-134a": HFC134A, "R-410A": (HFC32 + HFC125) / 2}  # R-410A is half HFC-32, half HFC-125 by mass

# 2006 IPCC Guidelines, Volume 2, Chapter 2, Table 2.3 (manufacturing industries), kg per TJ on a net basis
GAS_PER_TJ = F(56100) + 1 * CH4_FOSSIL + F("0.1") * N2O
DIESEL_PER_TJ = F(74100) + 3 * CH4_FOSSIL + F("0.6") * N2O
# Table 1.2: 43.0 TJ per 1000 t of diesel. 0.845 kg per litre is an assumption of the demonstration.
DIESEL_TJ_PER_LITRE = F("43.0") * F("0.845") / 10**6
# Fictional gas certificate: 37.5 MJ/m3 gross, 90 % of it net
GAS_TJ_PER_M3 = F("37.5") * F("0.90") / 10**6
GRID_PER_KWH = F("0.64")  # invented for the demonstration; not a published value

# 95 % half-widths in %. Gases: 2006 IPCC Guidelines as chosen for the demonstration (CO2 of gas 4, of diesel 3, CH4 and
# N2O 100). Grid 15 and gas certificate 2 are invented. A bill or a meter reading counts as +-2 (a CarbonOS assumption).
READING, GRID_PCT, CERTIFICATE_PCT = 2, 15, 2
FUEL_GASES = {"natural_gas": (GAS_TJ_PER_M3, {"co2": (F(56100), 4), "ch4": (1 * CH4_FOSSIL, 100), "n2o": (F("0.1") * N2O, 100)}),
              "diesel": (DIESEL_TJ_PER_LITRE, {"co2": (F(74100), 3), "ch4": (3 * CH4_FOSSIL, 100), "n2o": (F("0.6") * N2O, 100)})}

KG_PER_UNIT = {"electricity": GRID_PER_KWH, "natural_gas": GAS_TJ_PER_M3 * GAS_PER_TJ, "diesel": DIESEL_TJ_PER_LITRE * DIESEL_PER_TJ}
SCOPE = {"electricity": "scope2_location_kg", "natural_gas": "scope1_kg", "diesel": "scope1_kg", "refrigerant": "scope1_kg"}


def records(fx):
    """(period, facility, type, state, quantity, kg CO2e); state is what the dataset says at the start."""
    live = {(b["facility"], b["month"]) for b in fx["bills"] if b.get("upload_live")}

    def period(day):
        return next(p["key"] for p in fx["periods"] if p["start_date"] <= day <= p["end_date"])
    for s in fx["monthly"]:
        for month, value in s["values"].items():
            if value is None:
                continue
            state = fx["monthly_exceptions"].get(f"{s['facility']}/{s['type']}/{month}", "APPROVED")
            if s["type"] == "electricity" and (s["facility"], month) in live:
                state = "LIVE"
            q = F(value)
            yield period(f"{month}-01"), s["facility"], s["type"], state, q, q * KG_PER_UNIT.get(s["type"], 0)
    for a in fx["other_activities"]:
        if a["type"] == "refrigerant":  # stock at start + bought - stock at end - returned; no charge changed
            m = {k: F(v) for k, v in a["mass_balance"].items()}
            q = m["stored_start_kg"] + m["purchased_kg"] - m["stored_end_kg"] - m["returned_or_sold_kg"]
            kg = q * REFRIGERANT[a["refrigerant"]]
        else:
            q = F(a["quantity"])
            kg = q * KG_PER_UNIT[a["type"]]
        yield period(a["start"]), a["facility"], a["type"], a["state"], q, kg


def half_widths(fx, rows):
    """95 % half-width in % for scope 1 and scope 2. One error source is one entry; its effects add up first."""
    effect = {}  # (scope, source) -> kg

    def add(kind, source, kg, pct):
        effect[SCOPE[kind], source] = effect.get((SCOPE[kind], source), F(0)) + kg * F(pct) / 100

    refrigerants = [a for a in fx["other_activities"] if a["type"] == "refrigerant"]
    for n, (period, facility, kind, _, quantity, kg) in enumerate(rows):
        if kind == "electricity":
            add(kind, n, kg, READING)
            add(kind, "grid factor", kg, GRID_PCT)
        elif kind in FUEL_GASES:
            add(kind, n, kg, READING)
            tj, gases = FUEL_GASES[kind]
            for gas, (per_tj, pct) in gases.items():
                add(kind, (kind, gas), quantity * tj * per_tj, pct)
            if kind == "natural_gas":
                add(kind, ("certificate", facility), kg, CERTIFICATE_PCT)
        elif kind == "refrigerant":  # four weighings, each wrong on its own; no equipment came or went
            span = next(p for p in fx["periods"] if p["key"] == period)
            a = next(a for a in refrigerants if a["facility"] == facility and span["start_date"] <= a["start"] <= span["end_date"])
            for name, value in a["mass_balance"].items():
                add(kind, (n, name), F(value) * REFRIGERANT[a["refrigerant"]], READING)
    out = {}
    for name, scope in (("scope1", "scope1_kg"), ("scope2_location", "scope2_location_kg")):
        kg = sum(r[5] for r in rows if SCOPE.get(r[2]) == scope)
        squares = sum(e * e for (s, _), e in effect.items() if s == scope)
        out[name] = f"{math.sqrt(squares) / float(kg) * 100:.4f}"
    return out


def total(fx, period, states):
    rows = [r for r in records(fx) if r[0] == period and r[3] in states]
    out = {"scope1_kg": F(0), "scope2_location_kg": F(0), "by_facility": {}, "by_activity": {}, "solar_kwh": F(0)}
    for _, facility, kind, _, quantity, kg in rows:
        if kind == "onsite_renewable_generation":
            out["solar_kwh"] += quantity
            continue
        out[SCOPE[kind]] += kg
        site = out["by_facility"].setdefault(facility, {"scope1_kg": F(0), "scope2_location_kg": F(0)})
        site[SCOPE[kind]] += kg
        out["by_activity"][kind] = out["by_activity"].get(kind, F(0)) + kg
    out["uncertainty_pct"] = half_widths(fx, rows)
    # Without contracts or a residual mix, the market-based figure uses the grid average and says so.
    out["scope2_market_kg"] = out["scope2_location_kg"]
    out["scope3_kg"] = sum((F(s["quantity"]) * F(s["factor_kgco2e_per_unit"]) for s in fx["scope3"]
                            if s["period"] == period and s["state"] == "APPROVED"), F(0))
    span = next(p for p in fx["periods"] if p["key"] == period)
    out["missing_months"] = sorted(f"{s['facility']}/{s['type']}/{m}" for s in fx["monthly"] for m, v in s["values"].items()
                                   if v is None and span["start_date"][:7] <= m <= span["end_date"][:7])
    return out


def decimal6(x: F) -> str:
    n = x * 10**6
    q = (2 * n.numerator + n.denominator) // (2 * n.denominator)  # half up; all values here are positive
    return f"{q // 10**6}.{q % 10**6:06d}"


def plain(v):
    if isinstance(v, F):
        return decimal6(v)
    return {k: plain(x) for k, x in sorted(v.items())} if isinstance(v, dict) else v


def expected():
    fx = json.loads((FIXTURE / "fixture.json").read_text(encoding="utf-8"))
    return {
        "about": "Written by scripts/demo/independent_totals.py, a calculation separate from CarbonOS.",
        "unit": "kg CO2e", "tolerance_kg": "0.001", "dataset_version": fx["version"],
        "stages": {
            "fy2425_locked": plain(total(fx, "fy2425", {"APPROVED"})),
            "fy2526_start": plain(total(fx, "fy2526", {"APPROVED"})),
            "fy2526_after_live_bill": plain(total(fx, "fy2526", {"APPROVED", "LIVE"})),
            "fy2526_all_pending_approved": plain(total(fx, "fy2526", {"APPROVED", "LIVE", "SUBMITTED"})),
        },
    }


if __name__ == "__main__":
    text = json.dumps(expected(), indent=1, ensure_ascii=False) + "\n"
    if "--write" in sys.argv:
        EXPECTED.write_text(text, encoding="utf-8")
    elif "--check" in sys.argv:
        if EXPECTED.read_text(encoding="utf-8") != text:
            sys.exit("expected_totals.json is out of date")
        print("expected_totals.json matches the independent calculation")
    else:
        print(text)
