"""
A decarbonization plan: checked assumptions in, a scenario out. No database, no clock, no hidden default.

Every number is either in the base year (approved records), or an assumption with its class of evidence and its source. A
measure that lacks one is not eligible, and the answer says which. The result is a planning estimate: not a forecast, not a
measured saving, not a credit. The same input gives the same result and the same hash.
"""
import hashlib
import json
import math
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from . import decarb_economics as money
from . import decarb_model as dm
from . import decarb_optimizer as opt
from .ledger import canonical_json

CONTRACT = "carbonos-scenario/1"
HERE = Path(__file__).resolve().parent
_RAW = (HERE / "decarb_measures.json").read_bytes()
LIBRARY = json.loads(_RAW)
LIBRARY_SHA256 = hashlib.sha256(_RAW).hexdigest()
KINDS = {m["id"]: m for m in LIBRARY["measures"]}
CLASSES = tuple(LIBRARY["evidence_classes"])
WEAK = "ILLUSTRATIVE"
GOALS = {"max_reduction": "max_reduction", "min_cost": "min_cost", "reach_target": "min_cost"}
ECONOMY = {  # key: (lowest, highest)
    "discount_pct": (0, 40), "inflation_pct": (0, 40), "growth_pct": (-20, 20), "grid_change_pct": (-20, 20), "price_change_pct": (-20, 20)}
PRICES = {"price_electricity": "electricity", "price_gas": "gas", "price_export": "export"}
NEEDS_CARRIER = {"electricity": "purchased_kwh", "natural_gas": "gas_m3", "refrigerant": "refrigerants"}
RANGES = {  # low and high value of each assumption that the sensitivity test changes, one at a time
    "price": (0.8, 1.2), "saving": (0.75, 1.1), "capex": (0.9, 1.3), "opex": (0.75, 1.25), "discount": (-0.03, 0.03), "life": (0.75, 1.25),
    "grid": (0.85, 1.15), "growth": (-0.02, 0.02), "delay_years": (0, 1), "rebound": (0.0, 0.1)}
WORSE = {"price": 0.8, "saving": 0.75, "capex": 1.3, "opex": 1.25, "discount": 0.03, "life": 0.75, "delay_years": 1, "rebound": 0.1}
BETTER = {"price": 1.2, "saving": 1.1, "capex": 0.9, "opex": 0.75, "discount": -0.03, "life": 1.25}


def sha(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode()).hexdigest()


def clean(obj, digits=10):
    """Ten significant digits: enough for every use, and the last bits of a sum differ between processors."""
    if isinstance(obj, dict):
        return {k: clean(v, digits) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, np.ndarray)):
        return [clean(v, digits) for v in obj]
    if isinstance(obj, (float, np.floating)):
        return float(f"{obj:.{digits}g}") + 0.0 if math.isfinite(obj) else None
    return obj.item() if isinstance(obj, np.generic) else obj


def _why(code, **data):
    return {"code": code, **data}


class Assumptions:
    """Reads assumptions, notes why one cannot be used, and remembers every one that was."""

    def __init__(self, inputs: dict):
        self.currency, self.rates, self.used = inputs["currency"], inputs.get("currencies") or {}, []

    def read(self, where: str, key: str, given: Optional[dict], rule: dict, reasons: list):
        if not given or given.get("value") in (None, ""):
            reasons.append(_why("MISSING_INPUT", key=key))
            return None
        value = given["value"]
        if given.get("class") not in CLASSES or not str(given.get("source") or "").strip():
            reasons.append(_why("NO_SOURCE", key=key))
            return None
        if "choices" in rule:
            if value not in rule["choices"]:
                reasons.append(_why("OUT_OF_RANGE", key=key))
                return None
        else:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not rule["min"] <= value <= rule["max"]:
                reasons.append(_why("OUT_OF_RANGE", key=key, low=rule["min"], high=rule["max"]))
                return None
            other = given.get("currency")
            if "money" in str(rule.get("unit")) and other and other != self.currency:
                rate = self.rates.get(other)
                if not rate or not (rate.get("rate") or 0) > 0 or not rate.get("date") or not str(rate.get("source") or "").strip():
                    reasons.append(_why("CURRENCY_WITHOUT_RATE", key=key, currency=other))
                    return None
                value = value * rate["rate"]
        self.used.append({"where": where, "key": key, **{k: given.get(k) for k in ("value", "class", "source", "date", "currency") if given.get(k) is not None}})
        return value


def _candidate(c: dict, base: dict, survey: dict, given: dict, read: Assumptions):
    """(model measure or None, reasons it is not eligible)."""
    kind, reasons = KINDS.get(c["kind"]), []
    if kind is None:
        return None, [_why("UNKNOWN_MEASURE")]
    if kind["status"] == "DESCRIBED_ONLY":
        return None, [_why("NOT_MODELLED")]
    for carrier in kind["carriers"]:
        if carrier in NEEDS_CARRIER and not any(base[NEEDS_CARRIER[carrier]]) and kind["status"] != "ENABLER":
            if not (carrier == "natural_gas" and c["kind"] == "energy_management"):
                reasons.append(_why("NO_SUCH_ENERGY_USE", carrier=carrier))
    if "electricity" in kind["carriers"] and any(base["purchased_kwh"]) and base["rate_location"] is None:
        reasons.append(_why("NO_APPROVED_FACTOR", carrier="electricity"))
    if "natural_gas" in kind["carriers"] and any(base["gas_m3"]) and base["rate_gas"] is None:
        reasons.append(_why("NO_APPROVED_FACTOR", carrier="natural_gas"))
    if "natural_gas" in kind["carriers"] and c["kind"] != "energy_management" and any(base["gas_m3"]) and not base["gas_gj"]:
        reasons.append(_why("NO_HEATING_VALUE"))
    reasons += [_why("MISSING_SURVEY", key=k) for k in kind["survey"] if survey.get(k) is None and not (k in ("roof_m2", "pv_limit_kw") and k in given)]
    values = {}
    for key in kind["inputs"]:
        values[key] = read.read(c["id"], key, c["values"].get(key), LIBRARY["inputs"][key], reasons)
    again = values.get("capex")
    if c["values"].get("replacement_cost"):
        again = read.read(c["id"], "replacement_cost", c["values"]["replacement_cost"], LIBRARY["inputs"]["replacement_cost"], reasons)
    v = lambda k: values.get(k)
    if not reasons:
        if c["kind"] == "efficient_motors" and v("efficiency_new_pct") <= v("efficiency_old_pct"):
            reasons.append(_why("NOT_AN_IMPROVEMENT", key="efficiency_new_pct"))
        if c["kind"] == "variable_speed_drives" and v("drive_saving_pct") > 100 * (1 - (v("speed_ratio_pct") / 100) ** 3) + 1e-9:
            reasons.append(_why("ABOVE_THE_PHYSICAL_LIMIT", key="drive_saving_pct", high=round(100 * (1 - (v("speed_ratio_pct") / 100) ** 3), 1)))
        if c["kind"] == "boiler_replacement" and v("new_stack_loss_pct") + v("new_other_loss_pct") >= survey["stack_loss_pct"] + survey["other_loss_pct"]:
            reasons.append(_why("NOT_AN_IMPROVEMENT", key="new_stack_loss_pct"))
        if c["kind"] == "refrigerant_replacement" and v("new_gwp") >= min(co2e / kg for kg, co2e in base["refrigerants"].values()):
            reasons.append(_why("NOT_AN_IMPROVEMENT", key="new_gwp"))
    if reasons:
        return None, reasons
    if not 1 <= c["order_year"]:
        return None, [_why("OUT_OF_RANGE", key="order_year")]
    common = ("capex", "opex_change", "life_years", "lead_months", "downtime_days")
    return dm.Measure(id=c["id"], kind=c["kind"], order_year=c["order_year"], values={k: x for k, x in values.items() if k not in common},
                      capex=v("capex"), opex_change=v("opex_change"), life_years=int(v("life_years")), lead_months=v("lead_months"),
                      downtime_days=v("downtime_days"), replacement_cost=again), []


def _survey(site_id: str, base: dict, given: dict, read: Assumptions, reasons: list) -> dict:
    out = {}
    for key, rule in LIBRARY["facility_inputs"].items():
        if key in given:
            found = []
            value = read.read(site_id, key, given[key], rule, found)
            if value is not None:
                out[key] = value
            elif given[key].get("value") not in (None, ""):
                reasons += [{**r, "facility_id": site_id} for r in found]
    uses = sum(out.get(f"{u}_pct") or 0 for u in dm.USES)
    if uses > 100:
        reasons.append(_why("SHARES_ABOVE_100", facility_id=site_id, group="electricity", total=uses))
    if sum(out.get(k) or 0 for k in ("distribution_loss_pct", "trap_loss_pct", "condensate_loss_pct")) >= 100 \
            or (out.get("stack_loss_pct") or 0) + (out.get("other_loss_pct") or 0) >= 100:
        reasons.append(_why("SHARES_ABOVE_100", facility_id=site_id, group="steam", total=None))
    return out


class Plan:
    """The checked inputs as model objects. `reasons` not empty: nothing can be calculated."""

    def __init__(self, baseline: dict, inputs: dict):
        self.baseline, self.inputs, self.reasons = baseline, inputs, list(baseline.get("problems") or [])
        read = Assumptions(inputs)
        self.basis, self._references = inputs["basis"], {}
        economy, e = inputs["economy"], {}
        for key, (low, high) in ECONOMY.items():
            if key == "inflation_pct" and inputs["rate_basis"] == "real":
                continue
            e[key] = read.read("economy", key, economy.get(key), {"unit": "%", "min": low, "max": high}, self.reasons)
        pct = lambda k: (e.get(k) or 0) / 100
        self.rates = money.Rates(inputs["rate_basis"], pct("discount_pct"), pct("inflation_pct"))
        self.case = dm.Case(years=inputs["years"], growth=pct("growth_pct"), grid_change=pct("grid_change_pct"), price_change=pct("price_change_pct"))
        self.candidates, sites, seen = [], [], set()
        for b in baseline["sites"]:
            given = inputs["sites"].get(b["id"]) or {}
            survey = _survey(b["id"], b, given, read, self.reasons)
            wanted = [c for c in inputs["measures"] if c["facility_id"] == b["id"]]
            prices, measures = {}, []
            for key, name in PRICES.items():
                needed = name != "export" and wanted and any(b["purchased_kwh" if name == "electricity" else "gas_m3"])
                if needed or given.get(key):
                    found = []
                    value = read.read(b["id"], key, given.get(key), {"unit": "money", "min": 0, "max": 1e6}, found)
                    self.reasons += [{**r, "facility_id": b["id"]} for r in found]
                    prices[name] = value or 0.0
            for c in wanted:
                if c["id"] in seen:
                    self.reasons.append(_why("SAME_ID_TWICE", id=c["id"]))
                seen.add(c["id"])
                m, why = _candidate(c, b, survey, given, read)
                if m and m.order_year > inputs["years"]:
                    m, why = None, [_why("OUT_OF_RANGE", key="order_year")]
                if m and c["kind"] == "rooftop_pv" and m.values["export_allowed"] and not given.get("price_export"):
                    m, why = None, [_why("MISSING_INPUT", key="price_export")]
                self.candidates.append({"id": c["id"], "kind": c["kind"], "facility_id": b["id"], "use": c["use"], "order_year": c["order_year"],
                                        "eligible": m is not None, "reasons": why})
                if m and c["use"] != "off":
                    measures.append(m)
            sites.append(dm.Site(
                id=b["id"], purchased_kwh=tuple(b["purchased_kwh"]), own_solar_kwh=tuple(b["own_solar_kwh"]), gas_m3=tuple(b["gas_m3"]), gas_gj=b["gas_gj"],
                refrigerants={k: tuple(v) for k, v in b["refrigerants"].items()}, other_scope1_kg=b["other_scope1_kg"], rate_location=b["rate_location"],
                rate_market=b["rate_market"], rate_gas=b["rate_gas"], survey=survey, prices=prices, measures=tuple(measures),
                other_scope2_kg=tuple(b["other_scope2_kg"])))
        known = {b["id"] for b in baseline["sites"]}
        self.reasons += [_why("UNKNOWN_FACILITY", id=c["id"]) for c in inputs["measures"] if c["facility_id"] not in known]
        self.sites = sites
        self.used = read.used
        for c in self.candidates:
            if c["use"] == "required" and not c["eligible"]:
                self.reasons.append(_why("REQUIRED_NOT_ELIGIBLE", id=c["id"]))
        if self.basis == "market" and any(s.rate_market is None and any(s.purchased_kwh) for s in sites):
            self.reasons.append(_why("MARKET_BASIS_NOT_AVAILABLE"))
        self.order = {m.id: i for i, m in enumerate(m for s in sites for m in s.measures)}  # place in the 64-bit choice
        self.total = len(self.order)
        if self.total > opt.MAX_TOTAL or any(len(s.measures) > opt.MAX_PER_SITE for s in sites):
            self.reasons.append(_why("PLAN_TOO_LARGE", per_site=opt.MAX_PER_SITE, total=opt.MAX_TOTAL))
        self.required = {c["id"] for c in self.candidates if c["use"] == "required"}

    def bit(self, measure_id: str) -> int:
        return 1 << (self.total - 1 - self.order[measure_id])

    def ids(self, mask: int) -> List[str]:
        return [i for i in self.order if mask & self.bit(i)]

    def rows(self, site: dm.Site, masks: List[int]) -> np.ndarray:
        return np.array([[bool(mask & self.bit(m.id)) for m in site.measures] for mask in masks], bool).reshape(len(masks), len(site.measures))

    # --- which combinations are allowed ---------------------------------------------------------

    def allowed(self, site: dm.Site, case: dm.Case):
        """(all 2^k combinations that respect the rules of the site, how many were checked)."""
        k = len(site.measures)
        rows = ((np.arange(1 << k)[:, None] >> np.arange(k)[::-1]) & 1).astype(bool) if k else np.zeros((1, 0), bool)
        ok = np.ones(len(rows), bool)
        kinds = defaultdict(list)
        for j, m in enumerate(site.measures):
            kinds[m.kind].append(j)
            if m.id in self.required:
                ok &= rows[:, j]
        roof, pv, down = np.zeros(len(rows)), np.zeros(len(rows)), defaultdict(lambda: np.zeros(len(rows)))
        for j, m in enumerate(site.measures):
            ok &= ~rows[:, j] | (rows[:, kinds[m.kind]].sum(axis=1) == 1)  # variants of one measure: one of them
            for other in KINDS[m.kind]["excludes"]:
                ok &= ~(rows[:, j] & rows[:, kinds.get(other, [])].any(axis=1))
            for other in KINDS[m.kind]["requires"]:  # must be working when this one starts
                ready = [i for i in kinds.get(other, []) if dm.first_year(site.measures[i], case) <= dm.first_year(m, case)]
                ok &= ~rows[:, j] | rows[:, ready].any(axis=1)
            if m.kind == "rooftop_pv":
                roof += rows[:, j] * m.values["capacity_kwp"] * m.values["roof_m2_per_kwp"]
                pv += rows[:, j] * m.values["capacity_kwp"]
            if m.kind == "solar_thermal":
                roof += rows[:, j] * m.values["collector_m2"]
            down[m.order_year] += rows[:, j] * m.downtime_days
        ok &= (roof <= (site.survey.get("roof_m2") or 0) + 1e-9) & (pv <= (site.survey.get("pv_limit_kw") or 0) + 1e-9)
        if site.survey.get("max_downtime_days") is not None:
            for days in down.values():
                ok &= days <= site.survey["max_downtime_days"] + 1e-9
        return rows[ok], len(rows)

    # --- figures --------------------------------------------------------------------------------

    def emissions(self, e: dm.Effect) -> np.ndarray:
        s2 = getattr(e, f"scope2_{self.basis}")
        return e.scope1 + np.where(np.isnan(s2), 0.0, s2)

    def flows(self, e: dm.Effect, reference: dm.Effect) -> np.ndarray:
        """Real cash flows against the reference: (combinations, years + 1)."""
        out = -(e.capex + e.replacements)
        out[:, 1:] += reference.energy_cost - e.energy_cost - e.running_cost
        return out

    def table(self, site: dm.Site, case: dm.Case, rates: money.Rates) -> opt.Table:
        rows, checked = self.allowed(site, case)
        reference = dm.base(site, case)
        year = self.inputs["limits"]["target_year"] - self.inputs["first_year"]
        n = len(rows)
        cost, saved, target = np.zeros(n), np.zeros(n), np.zeros(n)
        capex, capex_year = np.zeros((n,)), np.zeros((n, case.years + 1))
        discount = np.array(money.factors(rates.real, case.years))
        for at in range(0, n, 2048):  # a part at a time keeps the memory small
            part = slice(at, at + 2048)
            e = dm.evaluate(site, rows[part], case)
            avoided = self.emissions(reference) - self.emissions(e)
            cost[part], saved[part], target[part] = -(self.flows(e, reference) @ discount), avoided.sum(axis=1), avoided[:, year]
            capex_year[part], capex[part] = e.capex, e.capex.sum(axis=1)
        whole = lambda x, unit: np.rint(x * unit).astype(np.int64)
        bits = np.array([self.bit(m.id) for m in site.measures], np.int64)
        table = opt.Table(mask=rows @ bits if len(bits) else np.zeros(n, np.int64), count=rows.sum(axis=1).astype(np.int64), columns={
            "emissions": -whole(saved, opt.GRAMS), "target": -whole(target, opt.GRAMS), "cost": whole(cost, opt.CENTS),
            "capex": whole(capex_year, opt.CENTS).sum(axis=1), "capex_year": whole(capex_year, opt.CENTS)})
        table.checked = checked
        return table

    def tables(self, case: dm.Case = None, rates: money.Rates = None) -> List[opt.Table]:
        return [self.table(s, case or self.case, rates or self.rates) for s in self.sites]

    def base_year_kg(self) -> float:
        return sum(b["scope1_kg"] + (b[f"scope2_{self.basis}_kg"] or 0.0) for b in self.baseline["sites"])

    def limits(self, case: dm.Case) -> dict:
        """The limits in whole cents and grams. A target is a limit only when reaching it is the goal; otherwise it is shown beside
        the result."""
        given = self.inputs["limits"]
        yearly = given.get("yearly_budgets")
        out = {"budget": None if given["budget"] is None else round(given["budget"] * opt.CENTS),
               "yearly": None if not yearly else [round(x * opt.CENTS) for x in (yearly + [yearly[-1]] * case.years)[:case.years]] + [0], "target": None}
        if self.inputs["objective"] == "reach_target":
            out["target"] = self.goal(case)
        return out

    def target_reference(self, case: dm.Case) -> float:
        """Emissions of the target year without any measure."""
        if case not in self._references:
            t = self.inputs["limits"]["target_year"] - self.inputs["first_year"]
            self._references[case] = sum(float(self.emissions(dm.base(s, case))[0, t]) for s in self.sites)
        return self._references[case]

    def goal(self, case: dm.Case) -> Optional[int]:
        """The reduction the target asks for in the target year, as a negative number of grams."""
        pct = self.inputs["limits"].get("target_pct")
        return None if pct is None else -math.ceil((self.target_reference(case) - self.base_year_kg() * (1 - pct / 100)) * opt.GRAMS - 1e-6)


# --- one portfolio in words and figures ----------------------------------------------------------------

ENERGY = ("purchased", "own_solar", "generation", "self_used", "exported", "lost", "use", "heat_pump_kwh", "gas_m3", "boiler_gj", "solar_heat_gj", "heat_pump_gj")


def describe(plan: Plan, mask: int, case: dm.Case = None, rates: money.Rates = None) -> dict:
    case, rates = case or plan.case, rates or plan.rates
    years = range(plan.inputs["first_year"], plan.inputs["first_year"] + case.years)
    total, ref, flows, worst = defaultdict(lambda: np.zeros(case.years)), defaultdict(lambda: np.zeros(case.years)), np.zeros(case.years + 1), 0.0
    capex, again = np.zeros(case.years + 1), np.zeros(case.years + 1)
    market = all(s.rate_market is not None or not any(s.purchased_kwh) for s in plan.sites)
    for s in plan.sites:
        e, r = dm.evaluate(s, plan.rows(s, [mask]), case), dm.base(s, case)
        worst = float(np.maximum(worst, dm.imbalance(s, e)))  # keeps "not a number", which max() would lose
        flows += plan.flows(e, r)[0]
        capex, again = capex + e.capex[0], again + e.replacements[0]
        for x, out in ((e, total), (r, ref)):
            for key in ENERGY + ("scope1", "scope2_location", "scope2_market", "refrigerant_kg", "energy_cost", "running_cost"):
                out[key] = out[key] + np.nan_to_num(getattr(x, key)[0])
    if not worst < 1e-6:  # rounding is about 1e-16: this is an error of the model, and its figures must not be shown
        raise ArithmeticError(f"the energy balance does not close: {worst}")
    basis = f"scope2_{plan.basis}"
    path = [{"year": y, "reference_kg": ref["scope1"][i] + ref[basis][i], "scenario_kg": total["scope1"][i] + total[basis][i],
             "scope1_kg": total["scope1"][i], "scope2_location_kg": total["scope2_location"][i], "scope2_market_kg": total["scope2_market"][i] if market else None,
             "reference_scope1_kg": ref["scope1"][i], "reference_scope2_location_kg": ref["scope2_location"][i],
             "reference_scope2_market_kg": ref["scope2_market"][i] if market else None,
             **{k: total[k][i] for k in ENERGY}, "reference_purchased": ref["purchased"][i], "reference_gas_m3": ref["gas_m3"][i],
             "energy_saving": ref["energy_cost"][i] - total["energy_cost"][i], "running_cost": total["running_cost"][i], "energy_cost": total["energy_cost"][i]}
            for i, y in enumerate(years)]
    avoided = sum(p["reference_kg"] - p["scenario_kg"] for p in path)
    real, flow = rates.real, flows.tolist()
    net = money.npv(flow, real)
    later = [(p["reference_kg"] - p["scenario_kg"]) / 1000 / (1 + real) ** (i + 1) for i, p in enumerate(path)]
    t = plan.inputs["limits"]["target_year"] - plan.inputs["first_year"]
    before = plan.base_year_kg()
    running, cash = 0.0, []
    for i, f in enumerate(flow):
        running += f
        cash.append({"moment": i, "year": plan.inputs["first_year"] + max(i - 1, 0), "investment": -capex[i], "replacement": -again[i],
                     "yearly": f + capex[i] + again[i], "net": f, "cumulative": running})
    return {
        "measures": plan.ids(mask), "capex": capex.sum(), "replacements": again.sum(), "npv": net, "net_cost": -net,
        "irr": money.irr(flow), "payback": money.payback(flow), "discounted_payback": money.payback(flow, real),
        "avoided_kg": avoided, "avoided_scope1_kg": sum(p["reference_scope1_kg"] - p["scope1_kg"] for p in path),
        "avoided_scope2_location_kg": sum(p["reference_scope2_location_kg"] - p["scope2_location_kg"] for p in path),
        "avoided_scope2_market_kg": sum(p["reference_scope2_market_kg"] - p["scope2_market_kg"] for p in path) if market else None,
        "cost_per_tonne": money.cost_per_tonne(-net, avoided / 1000), "levelized_cost_per_tonne": money.cost_per_tonne(-net, sum(later)),
        "target_year": {"year": plan.inputs["limits"]["target_year"], "scenario_kg": path[t]["scenario_kg"], "avoided_kg": path[t]["reference_kg"] - path[t]["scenario_kg"],
                        "change_on_base_pct": 100 * (path[t]["scenario_kg"] / before - 1) if before else None},
        "path": path, "cash": cash, "balance_error": worst}


def _brief(d: dict) -> dict:
    return {k: d[k] for k in ("measures", "capex", "npv", "avoided_kg", "cost_per_tonne", "irr", "payback", "target_year")}


# --- cost curve and interactions -------------------------------------------------------------------------

def _needed(site: dm.Site, m: dm.Measure) -> set:
    return {o.id for o in site.measures if o.kind in KINDS[m.kind]["requires"]}


def curve(plan: Plan, mask: int) -> dict:
    """Each measure alone, and the chosen ones one after another. The second list adds up to the portfolio exactly."""
    discount = np.array(money.factors(plan.rates.real, plan.case.years))
    alone, steps, pairs = {}, [], []

    def worth(site, sets):
        rows = np.array([[m.id in chosen for m in site.measures] for chosen in sets], bool).reshape(len(sets), len(site.measures))
        e, r = dm.evaluate(site, rows, plan.case), dm.base(site, plan.case)
        return (plan.emissions(r) - plan.emissions(e)).sum(axis=1), -(plan.flows(e, r) @ discount), e.capex.sum(axis=1)

    chosen = set(plan.ids(mask))
    for s in plan.sites:
        if not s.measures:
            continue
        sets = [x for m in s.measures for x in (_needed(s, m), _needed(s, m) | {m.id})]
        kg, cost, capex = worth(s, sets)
        for j, m in enumerate(s.measures):
            a, b = 2 * j, 2 * j + 1
            alone[m.id] = {"id": m.id, "kind": m.kind, "facility_id": s.id, "avoided_kg": kg[b] - kg[a], "net_cost": cost[b] - cost[a],
                           "capex": capex[b] - capex[a], "after": sorted(_needed(s, m)), "order_year": m.order_year,
                           "first_year": plan.inputs["first_year"] - 1 + dm.first_year(m, plan.case), "chosen": m.id in chosen,
                           "cost_per_tonne": money.cost_per_tonne(cost[b] - cost[a], (kg[b] - kg[a]) / 1000)}
    price = lambda i: (alone[i]["cost_per_tonne"]["value"] is None, alone[i]["cost_per_tonne"]["value"] or 0.0, plan.order[i])
    for s in plan.sites:
        left, done, sets, line = [m for m in s.measures if m.id in chosen], set(), [set()], []
        while left:  # cheapest first, but never before what it needs
            ready = [m for m in left if not (_needed(s, m) & chosen) - done] or left
            m = min(ready, key=lambda m: price(m.id))
            left.remove(m)
            done.add(m.id)
            sets.append(set(done))
            line.append(m)
        if not line:
            continue
        kg, cost, capex = worth(s, sets)
        steps += [{"id": m.id, "kind": m.kind, "facility_id": s.id, "avoided_kg": kg[i + 1] - kg[i], "net_cost": cost[i + 1] - cost[i],
                   "capex": capex[i + 1] - capex[i], "cost_per_tonne": money.cost_per_tonne(cost[i + 1] - cost[i], (kg[i + 1] - kg[i]) / 1000)}
                  for i, m in enumerate(line)]
        two = [(a, b) for i, a in enumerate(line) for b in line[i + 1:]]
        if two:
            single, _, _ = worth(s, [{m.id} for m in line])
            both, _, _ = worth(s, [{a.id, b.id} for a, b in two])
            worth_of = {m.id: single[i] for i, m in enumerate(line)}
            pairs += [{"a": a.id, "b": b.id, "facility_id": s.id, "overlap_kg": worth_of[a.id] + worth_of[b.id] - both[i]} for i, (a, b) in enumerate(two)]
    pairs = sorted((p for p in pairs if abs(p["overlap_kg"]) >= 1), key=lambda p: (-abs(p["overlap_kg"]), p["a"], p["b"]))
    in_order = lambda rows: sorted(rows, key=lambda r: (r["cost_per_tonne"]["value"] is None, r["cost_per_tonne"]["value"] or 0.0, plan.order[r["id"]]))
    return {"alone": in_order(alone.values()), "in_portfolio": steps, "sum_alone_kg": sum(alone[i]["avoided_kg"] for i in chosen),
            "together_kg": sum(x["avoided_kg"] for x in steps), "interactions": pairs}


# --- the whole answer -------------------------------------------------------------------------------------

def _change(plan: Plan, target_grams: int) -> Optional[float]:
    """Emissions of the target year against the base year, in per cent, for one row of the solver."""
    base = plan.base_year_kg()
    return 100 * ((plan.target_reference(plan.case) + target_grams / opt.GRAMS) / base - 1) if base else None


def _target(plan: Plan, tables, limits, found) -> Optional[dict]:
    """Is the stated target reached, and the smallest investment that would do it."""
    goal = plan.goal(plan.case)
    if goal is None:
        return None
    cheapest = opt.solve(tables, "min_capex", yearly=limits["yearly"], target=goal)
    return {"pct": plan.inputs["limits"]["target_pct"], "year": plan.inputs["limits"]["target_year"], "reached": bool(found) and found["target"] <= goal,
            "needed": cheapest and cheapest["capex"] / opt.CENTS, "largest_change_pct": _change(plan, opt.solve(tables, "max_target_year")["target"])}


def _why_not(plan: Plan, tables, limits) -> List[dict]:
    """What stands in the way, with the figure that would make it possible."""
    empty = [s.id for s, t in zip(plan.sites, tables) if not len(t.mask)]
    if empty:
        return [_why("REQUIRED_MEASURES_CONFLICT", facility_id=i) for i in empty]
    money_only = {"budget": limits["budget"], "yearly": limits["yearly"]}
    if opt.solve(tables, "min_cost", **money_only) is None:
        return [_why("BUDGET_BELOW_REQUIRED_MEASURES", needed=opt.solve(tables, "min_capex")["capex"] / opt.CENTS)]
    change = lambda row: -_change(plan, row["target"])
    free = opt.solve(tables, "max_target_year")
    best = opt.solve(tables, "max_target_year", **money_only)
    if free["target"] > limits["target"]:
        return [_why("TARGET_OUT_OF_REACH", largest_pct=change(free), within_budget_pct=change(best))]
    return [_why("TARGET_NEEDS_MORE_MONEY", needed=opt.solve(tables, "min_capex", target=limits["target"])["capex"] / opt.CENTS, within_budget_pct=change(best))]


def fingerprints(baseline: dict, inputs: dict) -> dict:
    parts = {"baseline": baseline["sha256"], "inputs": sha(inputs), "library": LIBRARY_SHA256, "model": dm.MODEL, "solver": opt.SOLVER}
    return {**parts, "scenario": sha([CONTRACT, parts])}


def run(baseline: dict, inputs: dict, cached=None) -> dict:
    """cached(plan) may return the tables of the same plan with other limits; otherwise they are worked out here."""
    plan = Plan(baseline, inputs)
    out = {
        "contract": CONTRACT, "kind": "SCENARIO", "data_class": "PLANNING_ONLY", "status": "REFUSED", "reasons": plan.reasons, "basis": plan.basis,
        "currency": inputs["currency"], "money_basis": {"prices": "REAL_PRICES_OF_TODAY", "stated_rate": inputs["rate_basis"], "real_discount_rate": plan.rates.real},
        "fingerprints": fingerprints(baseline, inputs), "candidates": plan.candidates, "base_year_kg": plan.base_year_kg(),
        "base_year": {k: baseline[k] for k in ("period", "status", "origin", "calculation_run_id", "totals", "accounting_uncertainty")},
        "portfolio": None, "target": None, "alternatives": [], "frontier": [], "curve": None, "mv_plan": [], "solver": None,
        "scope3": "NOT_ESTIMATED", "carbon_price": "NONE_ASSUMED", "forecast_used": False,
        "uncertainty": {"accounting": baseline["accounting_uncertainty"], "forecast": "NOT_USED", "scenario": "SEE_SENSITIVITY", "combined": None},
        "evidence": _evidence(plan), "limitations": _limitations(plan)}
    if plan.reasons:
        return clean(out)
    try:
        tables = cached(plan) if cached else plan.tables()
        limits, goal = plan.limits(plan.case), GOALS[inputs["objective"]]
        if inputs["objective"] == "reach_target" and limits["target"] is None:
            return clean({**out, "reasons": [_why("TARGET_MISSING")]})
        found = opt.solve(tables, goal, **limits)
        points = opt.frontier(tables, limits["yearly"])
    except opt.TooLarge:
        return clean({**out, "reasons": [_why("PLAN_TOO_LARGE", per_site=opt.MAX_PER_SITE, total=opt.MAX_TOTAL)]})
    out["solver"] = {"name": opt.SOLVER, "objective": inputs["objective"], "status": "OPTIMAL" if found else "INFEASIBLE",
                     "proof": "EVERY_COMBINATION_OF_EACH_SITE_CHECKED", "gap": 0 if found else None, "combinations": sum(t.checked for t in tables),
                     "allowed": sum(len(t.mask) for t in tables), "resolution": {"kg": 1 / opt.GRAMS, "money": 1 / opt.CENTS},
                     "ties": ["LOWER_INVESTMENT", "OTHER_FIGURE", "FEWER_MEASURES", "ORDER_IN_PLAN"], "limits": inputs["limits"]}
    out["frontier"] = [{"capex": p["capex"] / opt.CENTS, "avoided_kg": -p["emissions"] / opt.GRAMS, "npv": -p["cost"] / opt.CENTS,
                        "change_on_base_pct": _change(plan, p["target"]), "measures": plan.ids(p["mask"])} for p in points]
    if all(len(t.mask) for t in tables):
        out["target"] = _target(plan, tables, limits, found)
    if not found:
        return clean({**out, "status": "INFEASIBLE", "reasons": _why_not(plan, tables, limits)})
    out.update(status="OPTIMAL", portfolio=describe(plan, found["mask"]), curve=curve(plan, found["mask"]))
    money_only = {"budget": limits["budget"], "yearly": limits["yearly"]}
    for name, row in (("max_reduction", opt.solve(tables, "max_reduction", **money_only)), ("min_cost", opt.solve(tables, "min_cost", **money_only)),
                      ("no_measures", {"mask": 0} if not plan.required else None)):
        if row:
            out["alternatives"].append({"name": name, "same_as_chosen": row["mask"] == found["mask"], **_brief(describe(plan, row["mask"]))})
    facility = {c["id"]: c["facility_id"] for c in plan.candidates}
    kinds = {c["id"]: c["kind"] for c in plan.candidates}
    out["mv_plan"] = [{"id": i, "kind": kinds[i], "facility_id": facility[i], "status": "NOT_STARTED", **KINDS[kinds[i]]["mv"], "reviewer": "NOT_NAMED"}
                      for i in out["portfolio"]["measures"]]
    for c in out["candidates"]:
        c["chosen"] = c["id"] in out["portfolio"]["measures"]
    return clean(out)


def _evidence(plan: Plan) -> dict:
    counts = {c: sum(u["class"] == c for u in plan.used) for c in CLASSES}
    return {"counts": counts, "total": len(plan.used), "weak": [{"where": u["where"], "key": u["key"]} for u in plan.used if u["class"] == WEAK],
            "status": "ILLUSTRATIVE" if counts[WEAK] or not plan.used else "STATED_NOT_REVIEWED"}


def _limitations(plan: Plan) -> List[dict]:
    kinds = {m.kind for s in plan.sites for m in s.measures}
    out = [_why("PLANNING_ESTIMATE"), _why("REFERENCE_IS_NOT_A_FORECAST"), _why("SCOPE3_AND_EQUIPMENT_NOT_COUNTED"), _why("NO_OUTSIDE_ENGINEER")]
    if plan.baseline["origin"] == "FICTIONAL_DEMONSTRATION":
        out.append(_why("FICTIONAL_DATA"))
    if any(b["own_generation"] for b in plan.baseline["sites"]):
        out.append(_why("OWN_GENERATORS_UNCHANGED"))
    if "rooftop_pv" in kinds:
        out.append(_why("SOLAR_TYPICAL_DAY"))
    if any(m.downtime_days for s in plan.sites for m in s.measures):
        out.append(_why("DOWNTIME_NOT_PRICED"))
    if any(b["share_not_whole"] for b in plan.baseline["sites"]):
        out.append(_why("COSTS_ARE_FOR_THE_WHOLE_SITE"))
    return out


# --- what if an assumption is wrong ----------------------------------------------------------------------

def _changed(plan: Plan, changes: dict):
    """(case, rates) with some assumptions changed together."""
    case, rates = plan.case, plan.rates
    for key, value in changes.items():
        if key == "discount":
            real = max(0.0, rates.real + value)
            rates = money.Rates("real", real)
        elif key == "growth":
            case = replace(case, growth=case.growth + value)
        else:
            case = replace(case, **{key: value})
    return case, rates


def sensitivity(baseline: dict, inputs: dict, ranges: dict = None) -> dict:
    """The chosen portfolio, and the best one, when one assumption at a time is lower or higher; then all unfavourable and all
    favourable values together. These are cases, not probabilities."""
    plan = Plan(baseline, inputs)
    out = {"contract": CONTRACT, "kind": "SENSITIVITY", "data_class": "PLANNING_ONLY", "status": "REFUSED", "reasons": plan.reasons, "cases": [],
           "fingerprints": fingerprints(baseline, inputs), "probabilities": "NONE", "ranges_class": WEAK}
    if plan.reasons:
        return clean(out)
    ranges = {**RANGES, **(ranges or {})}
    cases = [("central", "central", {})]
    for key, (low, high) in ranges.items():
        neutral = {"discount": 0, "growth": 0, "delay_years": 0, "rebound": 0.0}.get(key, 1.0)
        cases += [(key, side, {key: value}) for side, value in (("low", low), ("high", high)) if value != neutral]
    cases += [("all_unfavourable", "together", WORSE), ("all_favourable", "together", BETTER)]
    goal, solved = GOALS[inputs["objective"]], []
    for name, side, changes in cases:
        case, rates = _changed(plan, changes)
        tables, limits = plan.tables(case, rates), plan.limits(case)
        solved.append((name, side, changes, case, rates, tables, limits, opt.solve(tables, goal, **limits)))
    central = solved[0][-1]
    if central is None:
        return clean({**out, "status": "INFEASIBLE", "reasons": [_why("NO_PORTFOLIO")]})
    first = opt.OBJECTIVES[goal][0]

    def row(tables, mask):
        """The figures of one portfolio in one case, or None if its rules no longer allow it."""
        sums = defaultdict(int)
        for s, t in zip(plan.sites, tables):
            own = sum(plan.bit(m.id) for m in s.measures)
            at = np.flatnonzero(t.mask == (mask & own))
            if not len(at):
                return None
            for k in ("emissions", "cost", "capex", "target"):
                sums[k] += int(t.columns[k][at[0]])
            sums["capex_year"] = np.asarray(sums["capex_year"]) + t.columns["capex_year"][at[0]]
        return sums

    def fits(r, limits):
        return r is not None and (limits["budget"] is None or r["capex"] <= limits["budget"]) and (limits["target"] is None or r["target"] <= limits["target"]) \
            and (limits["yearly"] is None or bool((r["capex_year"] <= np.asarray(limits["yearly"])).all()))

    rivals = sorted({s[-1]["mask"] for s in solved if s[-1]}, reverse=True)
    regret, fails = {m: [] for m in rivals}, {m: 0 for m in rivals}
    for name, side, changes, case, rates, tables, limits, best in solved:
        d = describe(plan, central["mask"], case, rates)
        same = bool(best) and best["mask"] == central["mask"]
        out["cases"].append({"name": name, "side": side, "changes": changes, "npv": d["npv"], "avoided_kg": d["avoided_kg"], "capex": d["capex"],
                             "cost_per_tonne": d["cost_per_tonne"], "still_fits": fits(row(tables, central["mask"]), limits), "same_choice": same,
                             "best_measures": plan.ids(best["mask"]) if best else None})
        if best:
            for m in rivals:
                r = row(tables, m)
                if fits(r, limits):
                    regret[m].append((r[first] - best[first]) / (opt.CENTS if first == "cost" else opt.GRAMS))
                else:
                    fails[m] += 1
    tried = len(solved)
    out["stability"] = [{"id": i, "chosen": bool(central["mask"] & plan.bit(i)), "times_best": sum(bool(s[-1]) and bool(s[-1]["mask"] & plan.bit(i)) for s in solved),
                         "of": tried} for i in plan.order]
    safe = min(rivals, key=lambda m: (fails[m], max(regret[m], default=0.0), m != central["mask"], -m))
    out["robust"] = {"measures": plan.ids(safe), "same_as_chosen": safe == central["mask"], "worst_regret": max(regret[safe], default=None), "limits_broken_in": fails[safe],
                     "chosen_worst_regret": max(regret[central["mask"]], default=None), "chosen_limits_broken_in": fails[central["mask"]],
                     "unit": "money" if first == "cost" else "kg", "compared": len(rivals), "proof": "BEST_OF_THE_PORTFOLIOS_COMPARED"}
    out.update(status="CALCULATED", unstable=any(not c["same_choice"] for c in out["cases"]), ranges=ranges)
    return clean(out)
