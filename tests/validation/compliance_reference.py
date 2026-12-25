"""Second method for CBAM embedded emissions and product footprints. It imports nothing from the product.

The engine works good by good. This one works the other way round: it puts every tonne of CO2e into one pot for the process, in exact
fractions, empties the pot over the functional units and checks that nothing is left. Default values are read again from the data file.

    python tests/validation/compliance_reference.py      golden cases against figures worked out by hand, then 3000 random cases
"""
import json
import random
import sys
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLES = json.loads((ROOT / "inference/esg_rag/cbam_defaults.json").read_text(encoding="utf-8"))
f = lambda v: F(str(v or 0))


def default(cn, country, year):
    cn = cn.replace(" ", "")
    pct = {2026: 10, 2027: 20}.get(year, 30) if not cn.startswith(("28", "31")) else 1
    for table in {"BD": ("bangladesh", "other_countries"), "OTHER": ("other_countries",), "UNKNOWN": ("unknown_country",)}[country]:
        for n in (10, 8, 6, 4):
            row = TABLES[table].get(cn[:n]) if len(cn) >= n else None
            if row is not None:
                return f(row[-1] if isinstance(row, list) else row) * (100 + pct) / 100
    return None


def units(good):
    """Functional units in the whole quantity: clinker for cement, nitrogen for fertilisers, otherwise the goods themselves."""
    return f(good["tonnes"]) * f(good.get("clinker_share") or good.get("nitrogen_kg_per_t") or 1)


def process(p, year):
    """{cn: (direct tonnes, indirect tonnes)} that leave the process with each good."""
    cement_like = p["goods"][0]["cn"].startswith(("25", "28342", "2808", "2814", "31", "2601"))
    direct = f(p["direct_t"]) + f(p.get("heat_in_t")) + f(p.get("waste_gas_in_t")) - f(p.get("heat_out_t")) - f(p.get("waste_gas_out_t")) - f(p.get("electricity_out_t"))
    pot = {"direct": max(direct, F(0)), "indirect": f(p.get("electricity_mwh")) * f(p.get("electricity_t_per_mwh")) if cement_like else F(0)}
    for q in p.get("precursors") or []:
        if q["basis"] == "actual":
            pot["direct"] += f(q["tonnes"]) * f(q["direct_t_per_t"])
            if q["cn"].startswith(("25", "2601", "2808", "2814", "31")):
                pot["indirect"] += f(q["tonnes"]) * f(q.get("indirect_t_per_t"))
        else:
            pot["direct"] += f(q["tonnes"]) * default(q["cn"], q["country"], year)
    whole = sum(units(g) for g in p["goods"])
    out = {g["cn"].replace(" ", ""): tuple(pot[k] * units(g) / whole for k in ("direct", "indirect")) for g in p["goods"]}
    assert all(sum(v[i] for v in out.values()) == pot[k] for i, k in enumerate(("direct", "indirect")))
    return out


def cbam(data):
    """{cn: embedded tonnes}"""
    out = {}
    for p in data["processes"]:
        out.update({cn: sum(v) for cn, v in process(p, data["year"]).items()})
    return out


def footprint(data):
    """Kilograms for the whole output."""
    kg = F(0)
    for s in data["stages"]:
        kg += f(s["facility_kg"]) / f(s["facility_amount"]) * f(s["product_amount"]) if s["kind"] == "facility" else f(s["factor"]) * f(s["quantity"])
    return kg


def steel(tonnes=((20000, "7214 20 00"),), direct=1500, mwh=2100, precursors=(), name="Rolling"):
    return {"name": name, "direct_t": direct, "source": "log", "electricity_mwh": mwh, "electricity_t_per_mwh": 0.6, "electricity_source": "meter", "electricity_kind": "grid_default",
            "goods": [{"cn": cn, "tonnes": t, "source": "log"} for t, cn in tonnes], "precursors": list(precursors)}


def installation(*processes, total=None, year=2026):
    return {"year": year, "country": "BD", "period_start": f"{year}-01-01", "period_end": f"{year}-12-31",
            "installation": {"direct_t": sum(p["direct_t"] for p in processes) if total is None else total, "source": "log"}, "processes": list(processes)}


def cement(rows=((1000, "2523 29 00", 0.9), (500, "2523 90 00", 0.6)), **kw):
    p = {**steel((), 600, 1200), "name": "Cement", **kw}
    return {**p, "goods": [{"cn": cn, "tonnes": t, "clinker_share": s, "source": "log"} for t, cn, s in rows]}


billets = lambda t, **kw: {"cn": "7207 11 14", "tonnes": t, "country": "OTHER", "basis": "default", **kw}

# (name, input, {cn: tCO2e per tonne worked out by hand})
CBAM_GOLDEN = [
    ("one facility, one product", installation(steel()), {"72142000": 0.075}),  # 1500 / 20000; steel electricity does not count
    ("one facility, two products by mass", installation(steel(((18000, "7214 20 00"), (2000, "7216 21 00")))), {"72142000": 0.075, "72162100": 0.075}),
    ("two processes", installation(steel(), steel(((1000, "7326 90 98"),), 50, 10, name="Forging")), {"72142000": 0.075, "73269098": 0.05}),
    # 3.996 x 1.10 = 4.3956 per tonne of billet; 20600 t = 90549.36; (1500 + 90549.36) / 20000
    ("default precursor of 2026", installation(steel(precursors=[billets(20600)])), {"72142000": 4.602468}),
    ("default precursor of 2027", installation(steel(precursors=[billets(20600)]), year=2027), {"72142000": (1500 + 20600 * 3.996 * 1.2) / 20000}),
    ("actual precursor", installation(steel(precursors=[billets(20000, basis="actual", direct_t_per_t=2.0, indirect_t_per_t=0.3, source="supplier")])), {"72142000": 2.075}),
    # 900 + 300 = 1200 t clinker; direct 600 / 1200 = 0.5, electricity 720 / 1200 = 0.6; times the clinker share
    ("cement by clinker content", installation(cement()), {"25232900": 0.99, "25239000": 0.66}),
    ("heat sold", installation(steel(direct=1500) | {"heat_out_t": 500}, total=1500), {"72142000": 0.05}),
    # 200 kg N/t x 1000 t and 460 x 500: 200 000 + 230 000 = 430 000 kg N; 430 t / 430 000 kg = 0.001 per kg
    ("fertilisers by nitrogen", installation({**steel(((1, "x"),), 430, 0), "goods": [{"cn": "3105 20 10", "tonnes": 1000, "nitrogen_kg_per_t": 200, "source": "log"},
                                                                                      {"cn": "3102 90 00", "tonnes": 500, "nitrogen_kg_per_t": 460, "source": "log"}], "n2o_included": True}),
     {"31052010": 0.2, "31029000": 0.46})]

GAS = {"name": "Gas", "kind": "facility", "activity_types": ["natural_gas"], "facility_kg": 500_000, "rule": "mass", "allocation_source": "register"}
YARN = {"name": "Yarn", "kind": "material", "quantity": 1100, "unit": "kg", "factor": 3.0, "factor_source": "supplier"}


def product(*stages, output=1000, **kw):
    return {"product_name": "Fabric", "boundary": "cradle_to_gate", "declared_unit": "1 kg", "output_quantity": output, "output_source": "register", "stages": list(stages), "facility_types": ["natural_gas"], **kw}


FOOTPRINT_GOLDEN = [  # kilograms per unit, by hand
    ("one facility, one product", product({**GAS, "product_amount": 1000, "facility_amount": 1000}, YARN), 503.3),
    ("one facility, three products", product({**GAS, "product_amount": 1000, "facility_amount": 5000, "other_products": [2500, 1500]}, YARN), 103.3),
    ("machine hours", product({**GAS, "rule": "machine_hours", "product_amount": 30, "facility_amount": 120}, YARN), 128.3)]


def random_case(r):
    kind = r.choice(("steel", "cement"))
    if kind == "steel":
        codes = r.sample(("7214 20 00", "7216 21 00", "7326 90 98", "7304 19 10", "7213 10 00"), r.randint(1, 4))
        p = steel([(r.uniform(1, 9e4), c) for c in codes], r.uniform(0, 1e5), r.uniform(0, 1e5),
                  [billets(r.uniform(1, 1e5), country=r.choice(("OTHER", "BD", "UNKNOWN"))) if r.random() < .5 else billets(r.uniform(1, 1e5), basis="actual", direct_t_per_t=r.uniform(0, 5), source="s") for _ in range(r.randint(0, 3))])
    else:
        p = cement([(r.uniform(1, 9e5), c, r.uniform(.05, 1)) for c in r.sample(("2523 29 00", "2523 90 00", "2523 21 00"), r.randint(1, 3))], direct_t=r.uniform(0, 1e6), electricity_mwh=r.uniform(0, 1e5))
    p["heat_out_t"], p["heat_in_t"] = r.uniform(0, 1e3), r.uniform(0, 1e3)
    return installation(p, year=r.choice((2026, 2027, 2028, 2031)))


def main(cbam_engine, footprint_engine, random_cases=3000):
    """Differences found; empty when both methods and the hand figures agree."""
    out = []
    near = lambda x, y: abs(float(x) - float(y)) <= 1e-9 * max(1.0, abs(float(y)))
    r = random.Random(20261224)
    cases = [*CBAM_GOLDEN, *((f"random {n}", random_case(r), None) for n in range(random_cases))]
    for name, data, by_hand in cases:
        got, want = cbam_engine(data), cbam(data)
        if got["status"] != "CALCULATED":
            out.append((name, got["problems"]))
            continue
        for g in got["goods"]:
            if not near(g["embedded_t"], want[g["cn"]]) or by_hand and not near(g["specific"], by_hand[g["cn"]]):
                out.append((name, g["cn"], g["specific"], float(want[g["cn"]]) / g["tonnes"], by_hand and by_hand[g["cn"]]))
        if len(got["goods"]) != len(want) or not near(got["embedded_t"], sum(want.values())):
            out.append((name, "total", got["embedded_t"], float(sum(want.values()))))
    for name, data, by_hand in FOOTPRINT_GOLDEN:
        got, want = footprint_engine(data), footprint(data) / f(data["output_quantity"])
        if got["status"] != "CALCULATED" or not near(got["per_unit_kg"], want) or not near(by_hand, want):
            out.append((name, got["problems"], got["per_unit_kg"], float(want), by_hand))
    return out


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "inference/esg_rag"))  # the two engines alone: they need nothing else of the package
    import cbam as engine
    import footprint as engine2
    found = main(engine.calculate, engine2.calculate)
    print(f"{len(CBAM_GOLDEN)} CBAM and {len(FOOTPRINT_GOLDEN)} footprint golden cases, 3000 random CBAM cases: {len(found)} differences")
    for row in found[:20]:
        print(row)
    sys.exit(bool(found))
