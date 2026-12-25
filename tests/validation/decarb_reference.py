"""
A second calculation of decarbonization plans, for comparison only. It imports nothing from CarbonOS and no numpy: plain
loops, one combination, one year, one month and one hour at a time, written from docs/carbonos-v4/p06/03 to 07.

`best` tries every combination of all measures, so its answer is the optimum by definition.
"""
import itertools
import math

MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
EXCLUDES = {frozenset(("boiler_replacement", "boiler_tuning")), frozenset(("boiler_replacement", "economizer"))}
NEEDS = {"energy_management": "metering"}


def hours_of_use(pattern):
    if pattern == "two_shifts":  # 10 % of the day between 22 and 6 h, 90 % in the 16 hours between
        return [0.1 / 8 if h < 6 or h > 21 else 0.9 / 16 for h in range(24)]
    if pattern == "day":  # 95 % between 8 and 18 h
        return [0.95 / 10 if 8 <= h <= 17 else 0.05 / 14 for h in range(24)]
    return [1 / 24] * 24


def sunshine():
    raw = [math.sin(math.pi * (h - 5.5) / 12) if 6 <= h <= 17 else 0.0 for h in range(24)]
    return [x / math.fsum(raw) for x in raw]


SUNSHINE = sunshine()


def num(assumption):
    return None if assumption is None else assumption["value"]


class Measure:
    def __init__(self, given, place, site_name):
        self.id, self.kind, self.order, self.place, self.site = given["id"], given["kind"], given["order_year"], place, site_name
        self.v = {k: num(a) for k, a in given["values"].items()}
        self.required = given["use"] == "required"
        self.again = self.v.get("replacement_cost", self.v["capex"])
        self.start = self.order + math.ceil(self.v["lead_months"] / 12)  # first whole year of work
        self.life = int(self.v["life_years"])

    def works(self, year):
        return year >= self.start


def ways(site_measures, survey):
    """Is this set of measures of one site allowed?"""
    kinds = [m.kind for m in site_measures]
    if len(set(kinds)) < len(kinds):
        return False
    if any(frozenset(p) in EXCLUDES for p in itertools.combinations(kinds, 2)):
        return False
    for m in site_measures:
        if m.kind in NEEDS and not any(o.kind == NEEDS[m.kind] and o.start <= m.start for o in site_measures):
            return False
    roof = sum(m.v["capacity_kwp"] * m.v["roof_m2_per_kwp"] for m in site_measures if m.kind == "rooftop_pv") + sum(
        m.v["collector_m2"] for m in site_measures if m.kind == "solar_thermal")
    if roof > survey.get("roof_m2", 0) + 1e-9:
        return False
    if sum(m.v["capacity_kwp"] for m in site_measures if m.kind == "rooftop_pv") > survey.get("pv_limit_kw", 0) + 1e-9:
        return False
    if "max_downtime_days" in survey:
        for year in {m.order for m in site_measures}:
            if sum(m.v["downtime_days"] for m in site_measures if m.order == year) > survey["max_downtime_days"] + 1e-9:
                return False
    return True


def one_year(site, survey, prices, measures, year, economy, basis):
    """Energy, emissions and running money of one site in one year."""
    on = {m.kind: m for m in measures if m.works(year)}
    get = lambda kind, key: on[kind].v[key] / 100 if kind in on else 0.0
    grown = (1 + economy["growth"]) ** year
    bought, own_sun, gas = site["purchased_kwh"], site["own_solar_kwh"], site["gas_m3"]
    year_kwh = math.fsum(bought) + math.fsum(own_sun)

    # Electricity: each use on its own, in kWh.
    before = {u: year_kwh * grown * survey.get(u + "_pct", 0) / 100 for u in ("lighting", "motors", "compressed_air", "hvac")}
    rest = year_kwh * grown - math.fsum(before.values())
    lighting = before["lighting"] - before["lighting"] * get("led_lighting", "lighting_saving_pct")
    motors = before["motors"]
    if "efficient_motors" in on:
        m = on["efficient_motors"].v
        replaced = motors * m["replaced_share_pct"] / 100
        motors = motors - replaced + replaced * m["efficiency_old_pct"] / m["efficiency_new_pct"]  # same shaft work
    if "variable_speed_drives" in on:
        motors -= motors * get("variable_speed_drives", "driven_share_pct") * get("variable_speed_drives", "drive_saving_pct")
    air = before["compressed_air"] * (1 - get("compressed_air_leaks", "leak_share_pct") * get("compressed_air_leaks", "leak_repaired_pct"))
    cooling = before["hvac"] * (1 - get("hvac_optimization", "hvac_saving_pct"))
    kwh = math.fsum((lighting, motors, air, cooling, rest)) * (1 - get("energy_management", "electricity_saving_pct"))

    # Steam: what the process needs, what gets lost on the way, what the boiler burns.
    m3 = math.fsum(gas) * grown
    burned = sun_heat = pumped = 0.0
    if m3 and survey.get("boiler_fuel_pct"):
        part = survey["boiler_fuel_pct"] / 100
        fuel = site["gas_gj"] * grown * part
        made = fuel * (100 - survey["stack_loss_pct"] - survey["other_loss_pct"]) / 100
        pipes, traps, drain = (made * survey[k] / 100 for k in ("distribution_loss_pct", "trap_loss_pct", "condensate_loss_pct"))
        process = made - pipes - traps - drain
        care = 1 - get("energy_management", "fuel_saving_pct")
        hot_water, dry = process * survey["hot_water_pct"] / 100 * care, process * (100 - survey["hot_water_pct"]) / 100 * care
        open_need = hot_water * (1 - get("wastewater_heat_recovery", "hot_water_covered_pct"))
        if "solar_thermal" in on:
            c = on["solar_thermal"].v
            yearly = c["collector_m2"] * c["collector_yield_kwh_per_m2"] * 3.6 / 1000
            for i in range(12):
                sun_heat += min(yearly * MONTH_DAYS[i] / 365, open_need * gas[i] / math.fsum(gas))
        if "heat_pump" in on:
            pumped = min(hot_water * get("heat_pump", "heat_pump_covered_pct"), open_need - sun_heat)
            kwh += pumped / on["heat_pump"].v["cop"] * 1000 / 3.6
        stack, other = survey["stack_loss_pct"] / 100, survey["other_loss_pct"] / 100
        if "boiler_replacement" in on:
            stack, other = get("boiler_replacement", "new_stack_loss_pct"), get("boiler_replacement", "new_other_loss_pct")
        stack -= stack * get("boiler_tuning", "stack_loss_cut_pct")
        stack -= stack * get("economizer", "stack_heat_recovered_pct")
        steam = dry + open_need - sun_heat - pumped + pipes * (1 - get("steam_insulation", "insulation_cut_pct")) \
            + traps * (1 - get("steam_traps", "trap_cut_pct")) + drain * (1 - get("condensate_recovery", "condensate_cut_pct"))
        burned = steam / (1 - stack - other)
        m3 = m3 * (1 - part) * care + m3 * part * burned / fuel
    elif m3 and not survey.get("boiler_fuel_pct"):
        pass  # the gas serves something this model does not know, so it stays

    # Hour by hour: old panels first, then new ones, then the grid.
    pattern = hours_of_use(survey.get("operation"))
    made_new = used_new = sold = used_old = 0.0
    pv = on.get("rooftop_pv")
    for i in range(12):
        month_kwh = kwh * (bought[i] + own_sun[i]) / year_kwh if year_kwh else 0.0
        for h in range(6, 18):
            need = month_kwh * pattern[h]
            old = min(need, own_sun[i] * SUNSHINE[h])
            used_old += old
            if pv:
                age = (year - pv.start) % pv.life
                new = pv.v["capacity_kwp"] * pv.v["yield_kwh_per_kwp"] * (1 - pv.v["degradation_pct"] / 100) ** age * MONTH_DAYS[i] / 365 * SUNSHINE[h]
                direct = min(new, need - old)
                made_new, used_new = made_new + new, used_new + direct
                if pv.v["export_allowed"]:
                    sold += min(new - direct, min(pv.v["capacity_kwp"], survey.get("pv_limit_kw", 0)) * MONTH_DAYS[i])
    grid = kwh - used_old - used_new

    leak = 1 - get("refrigerant_leaks", "refrigerant_cut_pct")
    cold = math.fsum((kg * on["refrigerant_replacement"].v["new_gwp"] if "refrigerant_replacement" in on else co2e) * leak for kg, co2e in site["refrigerants"].values())
    charged = grid + (used_new if pv and not pv.v["attributes_kept"] else 0.0)
    change = (1 + economy["grid_change"]) ** year
    scope2 = {b: charged * (site["rate_" + b] or 0) * change + site["other_scope2_kg"][i] * grown for i, b in enumerate(("location", "market"))}
    scope1 = site["other_scope1_kg"] * grown + m3 * (site["rate_gas"] or 0) + cold
    dearer = (1 + economy["price_change"]) ** year
    money = dearer * (grid * prices.get("electricity", 0) + m3 * prices.get("gas", 0) - sold * prices.get("export", 0)) \
        + math.fsum(m.v["opex_change"] - m.v.get("penalty_avoided", 0) for m in on.values())
    return {"kwh": kwh, "grid": grid, "used_old": used_old, "made": made_new, "used": used_new, "sold": sold, "m3": m3, "boiler_gj": burned, "sun_gj": sun_heat, "pump_gj": pumped,
            "cold": cold, "scope1": scope1, "scope2_location": scope2["location"], "scope2_market": scope2["market"], "kg": scope1 + scope2[basis], "money": money}


class Reference:
    def __init__(self, baseline, inputs):
        self.base, self.inputs, self.years, self.basis = {s["id"]: s for s in baseline["sites"]}, inputs, inputs["years"], inputs["basis"]
        e = inputs["economy"]
        pct = lambda k: (num(e.get(k)) or 0) / 100
        self.economy = {"growth": pct("growth_pct"), "grid_change": pct("grid_change_pct"), "price_change": pct("price_change_pct")}
        self.nominal = inputs["rate_basis"] == "nominal"
        self.discount, self.inflation = pct("discount_pct"), pct("inflation_pct") if inputs["rate_basis"] == "nominal" else 0.0
        self.survey = {i: {k: num(a) for k, a in inputs["sites"].get(i, {}).items()} for i in self.base}
        self.prices = {i: {n: s.get("price_" + n) or 0 for n in ("electricity", "gas", "export")} for i, s in self.survey.items()}
        self.measures, place = [], 0
        for i in self.base:  # in the order of the sites, then of the plan
            for m in inputs["measures"]:
                if m["facility_id"] == i and m["use"] != "off":
                    self.measures.append(Measure(m, place, i))
                    place += 1
        self.known, self.t = {}, inputs["limits"]["target_year"] - inputs["first_year"] + 1

    def site(self, i, chosen):
        """(money of each moment in the money of that moment, avoided kg of each year, investments of each moment, years)"""
        key = (i, tuple(m.id for m in chosen))
        if key not in self.known:
            args = (self.base[i], self.survey[i], self.prices[i])
            with_, without = ([one_year(*args, ms, y, self.economy, self.basis) for y in range(1, self.years + 1)] for ms in (chosen, []))
            flow, invest = [0.0] * (self.years + 1), [0.0] * (self.years + 1)
            for m in chosen:
                invest[m.order - 1] += m.v["capex"]
                worn = m.start + m.life
                while worn <= self.years:
                    flow[worn - 1] -= m.again
                    worn += m.life
            for y in range(self.years):
                flow[y + 1] += without[y]["money"] - with_[y]["money"]
            flow = [f - c for f, c in zip(flow, invest)]
            self.known[key] = flow, [a["kg"] - b["kg"] for a, b in zip(without, with_)], invest, with_
        return self.known[key]

    def value(self, ids):
        """Whole numbers of grams and hundredths, rounded for each site as the documentation says."""
        out = {"emissions": 0, "target": 0, "cost": 0, "capex": 0, "invest": [0] * (self.years + 1)}
        for i in self.base:
            flow, avoided, invest, _ = self.site(i, [m for m in self.measures if m.site == i and m.id in ids])
            if self.nominal:  # money of each year with its inflation, discounted at the nominal rate
                worth = math.fsum(f * (1 + self.inflation) ** t / (1 + self.discount) ** t for t, f in enumerate(flow))
            else:
                worth = math.fsum(f / (1 + self.discount) ** t for t, f in enumerate(flow))
            cents = [round(100 * c) for c in invest]
            out["emissions"] -= round(1000 * math.fsum(avoided))
            out["target"] -= round(1000 * avoided[self.t - 1])
            out["cost"] -= round(100 * worth)
            out["capex"] += sum(cents)
            out["invest"] = [a + b for a, b in zip(out["invest"], cents)]
        return out

    def flows(self, ids):
        rows = [self.site(i, [m for m in self.measures if m.site == i and m.id in ids])[0] for i in self.base]
        return [math.fsum(x) for x in zip(*rows)]

    def year(self, ids, y):
        """Sums over all sites in year y (1 = first)."""
        rows = [self.site(i, [m for m in self.measures if m.site == i and m.id in ids])[3][y - 1] for i in self.base]
        return {k: math.fsum(r[k] for r in rows) for k in rows[0]}

    def possible(self, ids):
        return all(m.id in ids for m in self.measures if m.required) and all(
            ways([m for m in self.measures if m.site == i and m.id in ids], self.survey[i]) for i in self.base)

    def base_kg(self):
        return math.fsum(s["scope1_kg"] + (s[f"scope2_{self.basis}_kg"] or 0) for s in self.base.values())

    def best(self):
        """(ids, value) of the best allowed combination, or (None, None). Every combination is tried."""
        limits, goal = self.inputs["limits"], self.inputs["objective"]
        yearly = limits.get("yearly_budgets")
        if yearly:
            yearly = [round(100 * x) for x in (yearly + [yearly[-1]] * self.years)[:self.years]] + [0]
        need = None
        if goal == "reach_target":
            without = self.year((), self.t)["kg"]
            need = -math.ceil((without - self.base_kg() * (1 - limits["target_pct"] / 100)) * 1000 - 1e-6)
        first, second = ("emissions", "cost") if goal == "max_reduction" else ("cost", "emissions")
        winner = None
        for bits in itertools.product((1, 0), repeat=len(self.measures)):
            ids = tuple(m.id for m, b in zip(self.measures, bits) if b)
            if not self.possible(ids):
                continue
            v = self.value(ids)
            if limits["budget"] is not None and v["capex"] > round(100 * limits["budget"]):
                continue
            if yearly and any(a > b for a, b in zip(v["invest"], yearly)):
                continue
            if need is not None and v["target"] > need:
                continue
            rank = (v[first], v["capex"], v[second], len(ids), tuple(1 - b for b in bits))
            if winner is None or rank < winner[0]:
                winner = rank, ids, v
        return (None, None) if winner is None else winner[1:]
