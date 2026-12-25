"""Made-up base years and plans for the tests of the Decarbonization Studio. Nothing here is a real factory or a typical value."""
import random

SOURCE = {"class": "ENGINEER", "source": "test"}
PCT = lambda r, a, b: round(r.uniform(a, b), 3)


def a(value, **kw):
    return {"value": value, **SOURCE, **kw}


def site(i="s1", kwh=1_200_000, solar=0, gas=600_000, **kw):
    month = [kwh / 12] * 12 if not isinstance(kwh, list) else kwh
    m3 = [gas / 12] * 12 if not isinstance(gas, list) else gas
    sun = [solar / 12] * 12
    out = {"id": i, "name": f"Site {i}", "purchased_kwh": month, "own_solar_kwh": sun, "gas_m3": m3, "gas_gj": sum(m3) * 0.034 or None,
           "refrigerants": {}, "other_scope1_kg": 1000.0, "other_scope2_kg": [0.0, 0.0], "rate_location": 0.6, "rate_market": 0.6, "rate_gas": 1.9,
           "contracts_for_electricity": False, "own_generation": False, "share_not_whole": False, **kw}
    out["scope1_kg"] = out["other_scope1_kg"] + sum(m3) * (out["rate_gas"] or 0) + sum(v[1] for v in out["refrigerants"].values())
    for n, b in enumerate(("location", "market")):
        r = out[f"rate_{b}"]
        out[f"scope2_{b}_kg"] = None if r is None else sum(month) * r + out["other_scope2_kg"][n]
    return out


def base(*sites, origin="APPROVED_RECORDS", problems=()):
    return {"period": {"id": "p", "name": "Test year", "start_date": "2025-01-01", "end_date": "2025-12-31", "revision": 1}, "status": "LOCKED", "calculation_run_id": "r",
            "origin": origin, "sites": list(sites), "problems": list(problems), "totals": {}, "accounting_uncertainty": {}, "sha256": "0" * 64}


SURVEY = {"lighting_pct": 10, "motors_pct": 50, "compressed_air_pct": 10, "hvac_pct": 10, "operation": "continuous", "boiler_fuel_pct": 90, "stack_loss_pct": 18, "other_loss_pct": 4,
          "distribution_loss_pct": 10, "trap_loss_pct": 5, "condensate_loss_pct": 8, "hot_water_pct": 40, "roof_m2": 10000, "pv_limit_kw": 5000, "price_electricity": 10, "price_gas": 30,
          "price_export": 6}
COST = {"capex": 1_000_000, "opex_change": 0, "life_years": 30, "lead_months": 0, "downtime_days": 0}
TYPICAL = {
    "led_lighting": {"lighting_saving_pct": 50}, "efficient_motors": {"replaced_share_pct": 40, "efficiency_old_pct": 88, "efficiency_new_pct": 94},
    "variable_speed_drives": {"driven_share_pct": 20, "speed_ratio_pct": 80, "drive_saving_pct": 40}, "compressed_air_leaks": {"leak_share_pct": 25, "leak_repaired_pct": 60},
    "hvac_optimization": {"hvac_saving_pct": 15},
    "rooftop_pv": {"capacity_kwp": 500, "yield_kwh_per_kwp": 1300, "degradation_pct": 0.5, "roof_m2_per_kwp": 6, "export_allowed": 0, "attributes_kept": 1},
    "power_factor": {"penalty_avoided": 200_000}, "boiler_tuning": {"stack_loss_cut_pct": 10}, "economizer": {"stack_heat_recovered_pct": 30},
    "boiler_replacement": {"new_stack_loss_pct": 8, "new_other_loss_pct": 2}, "steam_insulation": {"insulation_cut_pct": 60}, "steam_traps": {"trap_cut_pct": 70},
    "condensate_recovery": {"condensate_cut_pct": 60}, "wastewater_heat_recovery": {"hot_water_covered_pct": 35}, "solar_thermal": {"collector_m2": 1000, "collector_yield_kwh_per_m2": 600},
    "heat_pump": {"heat_pump_covered_pct": 40, "cop": 3.5}, "refrigerant_leaks": {"refrigerant_cut_pct": 60}, "refrigerant_replacement": {"new_gwp": 5}, "metering": {},
    "energy_management": {"electricity_saving_pct": 3, "fuel_saving_pct": 2}}


def measure(kind, i=None, facility="s1", year=1, use="optional", **values):
    return {"id": i or kind, "kind": kind, "facility_id": facility, "order_year": year, "use": use,
            "values": {k: a(v) for k, v in {**TYPICAL[kind], **COST, **values}.items() if v is not None}}


def plan(measures, sites=("s1",), survey=None, objective="max_reduction", budget=None, years=5, **kw):
    limits = {"budget": budget, "yearly_budgets": kw.pop("yearly", None), "target_pct": kw.pop("target", None), "target_year": 2026 + kw.pop("target_after", years)}
    economy = {k: a(v) for k, v in {"discount_pct": 8, "growth_pct": 0, "grid_change_pct": 0, "price_change_pct": 0, **kw.pop("economy", {})}.items()}
    return {"period_id": "p", "first_year": 2027, "years": years, "basis": "location", "currency": "BDT", "currencies": {}, "rate_basis": "real", "economy": economy,
            "sites": {s: {k: a(v) for k, v in {**SURVEY, **(survey or {})}.items() if v is not None} for s in sites}, "measures": list(measures), "limits": limits,
            "objective": objective, **kw}


def random_case(seed, most=12):
    """A base year of one to three sites and a plan with up to `most` measures, mixing everything the engine supports."""
    r = random.Random(seed)
    names = ["s1", "s2", "s3"][:r.choice((1, 1, 2, 2, 3))]
    sites, surveys = [], {}
    for n in names:
        kwh, gas = [r.uniform(20_000, 300_000) for _ in range(12)], [r.uniform(0, 150_000) for _ in range(12)]
        cold = {"R-134a": [r.uniform(1, 40), 0]} if r.random() < 0.6 else {}
        for v in cold.values():
            v[1] = v[0] * 1530
        sites.append(site(n, kwh, r.choice((0, r.uniform(10_000, 400_000))), gas, refrigerants=cold, rate_location=r.uniform(0.2, 0.9), rate_market=r.uniform(0.1, 0.9),
                          other_scope2_kg=[r.uniform(0, 9000), r.uniform(0, 9000)] if r.random() < 0.3 else [0.0, 0.0]))
        surveys[n] = {"lighting_pct": PCT(r, 0, 20), "motors_pct": PCT(r, 10, 55), "compressed_air_pct": PCT(r, 0, 12), "hvac_pct": PCT(r, 0, 13), "operation": r.choice(("continuous", "two_shifts", "day")),
                      "boiler_fuel_pct": PCT(r, 20, 100), "stack_loss_pct": PCT(r, 10, 25), "other_loss_pct": PCT(r, 1, 6), "distribution_loss_pct": PCT(r, 0, 20), "trap_loss_pct": PCT(r, 0, 12),
                      "condensate_loss_pct": PCT(r, 0, 15), "hot_water_pct": PCT(r, 0, 80), "roof_m2": r.choice((2000, 5000, 9000)), "pv_limit_kw": r.choice((300, 900, 3000)),
                      **({"max_downtime_days": r.choice((4, 8, 15))} if r.random() < 0.4 else {}), "price_electricity": PCT(r, 5, 15), "price_gas": PCT(r, 10, 50), "price_export": PCT(r, 0, 9)}
    years, measures = r.randint(1, 9), []
    kinds = sorted(TYPICAL)
    for n in range(max(r.randint(1, most), r.randint(1, most))):
        kind = r.choice(kinds + ["metering", "rooftop_pv", "heat_pump", "solar_thermal", "boiler_replacement"])
        where = r.choice(names)
        if kind.startswith("refrigerant") and not next(s for s in sites if s["id"] == where)["refrigerants"]:
            kind = "led_lighting"
        x = {k: v * r.uniform(0.5, 1.3) for k, v in TYPICAL[kind].items() if k not in ("efficiency_old_pct", "efficiency_new_pct", "speed_ratio_pct", "drive_saving_pct", "export_allowed", "attributes_kept")}
        if kind == "rooftop_pv":
            x.update(export_allowed=r.randint(0, 1), attributes_kept=r.randint(0, 1), capacity_kwp=r.choice((100, 400, 1200)))
        cost = {"capex": r.choice((0, 1e5, 2.5e5, 1e6, 3e6, round(r.uniform(1e4, 9e6), 2))), "opex_change": r.choice((0, round(r.uniform(-2e5, 4e5), 2))), "life_years": r.randint(1, 12),
                "lead_months": r.choice((0, 0, 3, 12, 14)), "downtime_days": r.choice((0, 1, 3, 6)), "replacement_cost": r.choice((None, 0, 1e5))}
        measures.append(measure(kind, f"m{n}", where, r.randint(1, years), r.choice(("optional",) * 30 + ("required",)), **x, **cost))
    total = sum(m["values"]["capex"]["value"] for m in measures)
    budget = r.choice((None, 0, *(round(total * r.uniform(0.05, 0.9), 2) for _ in range(6))))
    out = plan(measures, names, budget=budget, years=years, objective=r.choice(("max_reduction", "min_cost", "reach_target")), target=PCT(r, 0, 15), target_after=r.randint(1, years),
               basis=r.choice(("location", "market")), rate_basis=r.choice(("real", "nominal")),
               economy={"discount_pct": PCT(r, 0, 20), "inflation_pct": PCT(r, 0, 9), "growth_pct": r.choice((0, PCT(r, -4, 6))), "grid_change_pct": r.choice((0, PCT(r, -5, 2))), "price_change_pct": r.choice((0, PCT(r, -2, 5)))},
               **({"yearly": [round(total * r.uniform(0.1, 0.7), 2) for _ in range(r.randint(1, 3))]} if r.random() < 0.25 else {}))
    out["sites"] = {n: {k: a(v) for k, v in s.items()} for n, s in surveys.items()}
    return base(*sites), out
