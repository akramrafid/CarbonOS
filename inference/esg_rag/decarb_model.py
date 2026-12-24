"""
What a set of measures does to the energy and the emissions of one site, year by year. Planning only.

The base year comes from approved records; how the site uses that energy comes from a survey (shares, boiler losses). A
measure never subtracts "its" percentage from the total. It changes one term of a balance, and the balance is worked out
again for every combination:

* Electricity: use = lighting + motors + compressed air + air conditioning + other. Measures on the same use multiply.
  Then a heat pump adds its load, then solar power covers what is used in the same hour, and the grid supplies the rest.
      generation = used on site + exported + lost,     use = purchased + used from existing panels + used from new panels
* Steam: fuel x (1 - stack loss - other loss) = useful heat + pipe loss + trap loss + condensate loss.
  Hot water is served in this order: heat recovery, solar heat, heat pump, boiler.
* Refrigerants: what still leaks x the warming potential of what is then in the equipment.

One row of `chosen` is one combination of measures, so all combinations of a site are worked out together. A second program
(tests/validation/decarb_reference.py) does the same one by one, without this code.
"""
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Tuple

import numpy as np

MODEL = "carbonos-decarb-1.0"
KWH_GJ = 0.0036
MONTHS, HOURS = 12, 24
DAYS = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]) / 365  # share of a year; the order of months does not matter
SUN = np.array([np.sin(np.pi * (h - 6 + 0.5) / 12) if 6 <= h < 18 else 0.0 for h in range(HOURS)])
SUN = SUN / SUN.sum()
OPERATION = {  # share of a day's electricity in each hour
    "continuous": np.full(HOURS, 1 / 24),
    "two_shifts": np.array([0.0125 if h < 6 or h >= 22 else 0.05625 for h in range(HOURS)]),
    "day": np.array([0.095 if 8 <= h < 18 else 0.05 / 14 for h in range(HOURS)])}
USES = ("lighting", "motors", "compressed_air", "hvac")


@dataclass(frozen=True)
class Measure:
    id: str  # of the candidate, unique in the plan
    kind: str  # id in the library
    order_year: int  # 1 = first year of the plan
    values: Dict[str, float]
    capex: float
    opex_change: float
    life_years: int
    lead_months: float
    downtime_days: float
    replacement_cost: float


@dataclass(frozen=True)
class Site:
    id: str
    purchased_kwh: Tuple[float, ...]  # 12 months of the base year
    own_solar_kwh: Tuple[float, ...]
    gas_m3: Tuple[float, ...]
    gas_gj: Optional[float]  # net calorific value, whole year; None if the ledger has no heating value
    refrigerants: Dict[str, Tuple[float, float]]  # name -> (kg lost, kg CO2e)
    other_scope1_kg: float  # diesel and everything else that no measure touches
    rate_location: Optional[float]  # kg CO2e for one kWh bought, from the ledger's own calculation
    rate_market: Optional[float]
    rate_gas: Optional[float]  # kg CO2e for one m3
    survey: Dict[str, object]
    prices: Dict[str, float]  # electricity, gas, export (money for one unit)
    measures: Tuple[Measure, ...] = field(default_factory=tuple)
    other_scope2_kg: Tuple[float, float] = (0.0, 0.0)  # purchased steam and heat: location-based, market-based


@dataclass(frozen=True)
class Case:
    """Everything that is assumed about the years to come. The neutral values change nothing."""
    years: int
    growth: float = 0.0  # change of production each year; energy use follows it
    grid_change: float = 0.0  # change of the grid factor each year
    price_change: float = 0.0  # change of energy prices each year, above inflation
    saving: float = 1.0  # scales the effect of every measure
    capex: float = 1.0
    opex: float = 1.0
    price: float = 1.0
    grid: float = 1.0
    life: float = 1.0
    delay_years: int = 0
    rebound: float = 0.0  # share of a saving that more use takes back


@dataclass
class Effect:
    """Arrays of (combinations, years). Money in the prices of year 0."""
    purchased: np.ndarray
    own_solar: np.ndarray
    generation: np.ndarray
    self_used: np.ndarray
    exported: np.ndarray
    lost: np.ndarray
    use: np.ndarray
    heat_pump_kwh: np.ndarray
    gas_m3: np.ndarray
    boiler_gj: np.ndarray
    boiler_losses_gj: np.ndarray  # stack and other losses of the boiler
    steam_losses_gj: np.ndarray
    solar_heat_gj: np.ndarray
    heat_pump_gj: np.ndarray
    useful_gj: np.ndarray  # delivered by boiler, collectors and heat pump after recovery
    refrigerant_kg: np.ndarray  # CO2e
    scope1: np.ndarray
    scope2_location: np.ndarray
    scope2_market: np.ndarray
    energy_cost: np.ndarray
    running_cost: np.ndarray  # yearly costs of the measures, less avoided charges
    capex: np.ndarray  # (combinations, years + 1): index = moment, 0 = start of year 1
    replacements: np.ndarray  # same shape


def first_year(m: Measure, case: Case) -> int:
    """First whole year of operation. Part of a year is not counted, so a saving is never early."""
    return m.order_year + case.delay_years + int(np.ceil(m.lead_months / 12 - 1e-9))


def life(m: Measure, case: Case) -> int:
    return max(1, int(np.floor(m.life_years * case.life + 1e-9)))


def _pct(m: Measure, key: str, case: Case = None) -> float:
    v = m.values.get(key, 0.0) / 100
    return min(1.0, v * case.saving) if case else v


def _year(site: Site, active: np.ndarray, case: Case, t: int) -> dict:
    """One year for all combinations. active: (combinations, measures) True where the measure works in this year."""
    n = len(active)
    one = np.ones(n)
    grow = (1 + case.growth) ** t
    on = {}
    for j, m in enumerate(site.measures):
        on.setdefault(m.kind, []).append((m, active[:, j]))

    def cut(kind, share):
        """Product of what each measure of this kind leaves over."""
        left = one.copy()
        for m, a in on.get(kind, ()):
            left = left * np.where(a, 1 - share(m), 1.0)
        return left

    s = site.survey
    share = {u: float(s.get(f"{u}_pct") or 0) / 100 for u in USES}
    left = share["lighting"] * cut("led_lighting", lambda m: _pct(m, "lighting_saving_pct", case))
    left = left + share["motors"] * cut("efficient_motors", lambda m: _pct(m, "replaced_share_pct", case)
                                        * (1 - m.values["efficiency_old_pct"] / m.values["efficiency_new_pct"])) \
        * cut("variable_speed_drives", lambda m: _pct(m, "driven_share_pct") * _pct(m, "drive_saving_pct", case))
    left = left + share["compressed_air"] * cut("compressed_air_leaks", lambda m: _pct(m, "leak_share_pct") * _pct(m, "leak_repaired_pct", case))
    left = left + share["hvac"] * cut("hvac_optimization", lambda m: _pct(m, "hvac_saving_pct", case))
    left = left + (1 - sum(share.values()))
    left = left * cut("energy_management", lambda m: _pct(m, "electricity_saving_pct", case))
    left = 1 - (1 - left) * (1 - case.rebound)

    # --- steam and hot water ---
    gas = np.array(site.gas_m3)
    gas_total = gas.sum()
    fuel_share = float(s.get("boiler_fuel_pct") or 0) / 100 if gas_total and site.gas_gj else 0.0
    zero = np.zeros(n)
    heat = dict(boiler_gj=zero, boiler_losses_gj=zero, steam_losses_gj=zero, solar_heat_gj=zero, heat_pump_gj=zero, useful_gj=zero)
    pump_kwh, gas_m3 = zero, np.full(n, gas_total * grow)
    if fuel_share:
        fuel = site.gas_gj * fuel_share * grow
        stack, other = s["stack_loss_pct"] / 100, s["other_loss_pct"] / 100
        steam = fuel * (1 - stack - other)
        loss = [steam * s[k] / 100 for k in ("distribution_loss_pct", "trap_loss_pct", "condensate_loss_pct")]
        useful = steam - sum(loss)
        hot = useful * s["hot_water_pct"] / 100
        stack_now, other_now = one * stack, one * other
        for m, a in on.get("boiler_replacement", ()):
            stack_now, other_now = np.where(a, m.values["new_stack_loss_pct"] / 100, stack_now), np.where(a, m.values["new_other_loss_pct"] / 100, other_now)
        stack_now = stack_now * cut("boiler_tuning", lambda m: _pct(m, "stack_loss_cut_pct", case)) \
            * cut("economizer", lambda m: _pct(m, "stack_heat_recovered_pct", case))
        losses = loss[0] * cut("steam_insulation", lambda m: _pct(m, "insulation_cut_pct", case)) \
            + loss[1] * cut("steam_traps", lambda m: _pct(m, "trap_cut_pct", case)) \
            + loss[2] * cut("condensate_recovery", lambda m: _pct(m, "condensate_cut_pct", case))
        managed = cut("energy_management", lambda m: _pct(m, "fuel_saving_pct", case))
        hot_all = hot * managed
        hot_left = hot_all * cut("wastewater_heat_recovery", lambda m: _pct(m, "hot_water_covered_pct", case))
        month = gas / gas_total
        solar = sum((np.where(a, m.values["collector_m2"] * m.values["collector_yield_kwh_per_m2"] * case.saving * KWH_GJ, 0.0)
                     for m, a in on.get("solar_thermal", ())), zero)
        solar = np.minimum(solar[:, None] * DAYS, hot_left[:, None] * month).sum(axis=1)
        pump, power = zero, zero
        for m, a in on.get("heat_pump", ()):
            part = np.where(a, np.minimum(hot_all * _pct(m, "heat_pump_covered_pct"), hot_left - solar - pump), 0.0)
            pump, power = pump + part, power + part / m.values["cop"]
        delivered = (useful - hot) * managed + hot_left  # boiler, collectors and heat pump together
        boiler = (delivered - solar - pump + losses) / (1 - stack_now - other_now)
        boiler = fuel - (fuel - boiler) * (1 - case.rebound)
        delivered = boiler * (1 - stack_now - other_now) + solar + pump - losses  # a rebound is more useful heat
        pump_kwh = power / KWH_GJ
        gas_m3 = gas_total * grow * (1 - fuel_share) * managed + gas_total * grow * fuel_share * boiler / fuel
        heat = dict(boiler_gj=boiler, boiler_losses_gj=boiler * (stack_now + other_now), steam_losses_gj=losses, solar_heat_gj=solar,
                    heat_pump_gj=pump, useful_gj=delivered)

    # --- electricity, hour by hour of one typical day in each month ---
    bought, own = np.array(site.purchased_kwh), np.array(site.own_solar_kwh)
    month_use = bought + own
    total = month_use.sum()
    shape = OPERATION[s.get("operation") or "continuous"]
    use = total * grow * left + pump_kwh
    old = own[:, None] * SUN  # existing panels: they do not grow with production
    light = SUN > 0
    new = np.zeros((n, MONTHS, int(light.sum())))
    room, kept = np.zeros(n), np.ones(n, bool)
    for m, a in on.get("rooftop_pv", ()):
        worked = t - first_year(m, case)
        out = m.values["capacity_kwp"] * m.values["yield_kwh_per_kwp"] * case.saving * (1 - m.values["degradation_pct"] / 100) ** (worked % life(m, case))
        new = new + np.where(a, out, 0.0)[:, None, None] * (DAYS[:, None] * SUN[light])
        if m.values["export_allowed"]:
            room = room + np.where(a, m.values["capacity_kwp"], 0.0)
        kept = kept & ~(a & (not m.values["attributes_kept"]))
    profile = (month_use / total if total else DAYS)[:, None] * shape[light]
    load = use[:, None, None] * profile
    own_used = np.minimum(load, old[:, light])
    self_used = np.minimum(load - own_used, new)
    rest = new - self_used
    limit = np.minimum(room, float(s.get("pv_limit_kw") or 0))[:, None, None] * 365 * DAYS[:, None]
    exported = np.where(room[:, None, None] > 0, np.minimum(rest, limit), 0.0)
    add = lambda x: x.sum(axis=(1, 2))
    own_used, self_used, exported, generation = add(own_used), add(self_used), add(exported), add(new)
    purchased = use - own_used - self_used

    # --- refrigerants: every refrigerant recorded at the site ---
    leak = cut("refrigerant_leaks", lambda m: _pct(m, "refrigerant_cut_pct", case))
    refrigerant = zero
    for kg, co2e in site.refrigerants.values():
        now = one * co2e
        for m, a in on.get("refrigerant_replacement", ()):
            now = np.where(a, kg * m.values["new_gwp"], now)
        refrigerant = refrigerant + now * leak

    grid = case.grid * (1 + case.grid_change) ** t
    counted = purchased + np.where(kept, 0.0, self_used)  # certificates sold: used as though it came from the grid
    rate = lambda r, other: np.full(n, np.nan) if r is None and total else counted * (r or 0.0) * grid + other * grow
    price = case.price * (1 + case.price_change) ** t
    prices = site.prices
    running = zero
    for j, m in enumerate(site.measures):
        running = running + np.where(active[:, j], m.opex_change * case.opex - (m.values.get("penalty_avoided", 0.0) if m.kind == "power_factor" else 0.0), 0.0)
    return dict(
        purchased=purchased, own_solar=own_used, generation=generation, self_used=self_used, exported=exported, lost=generation - self_used - exported,
        use=use, heat_pump_kwh=pump_kwh, gas_m3=gas_m3, refrigerant_kg=refrigerant, **heat,
        scope1=site.other_scope1_kg * grow + (gas_m3 * site.rate_gas if site.rate_gas is not None else (zero if not gas_total else np.full(n, np.nan))) + refrigerant,
        scope2_location=rate(site.rate_location, site.other_scope2_kg[0]), scope2_market=rate(site.rate_market, site.other_scope2_kg[1]),
        energy_cost=price * (purchased * prices.get("electricity", 0.0) + gas_m3 * prices.get("gas", 0.0) - exported * prices.get("export", 0.0)),
        running_cost=running)


def evaluate(site: Site, chosen: np.ndarray, case: Case) -> Effect:
    """chosen: (combinations, measures) booleans."""
    n, k = np.asarray(chosen).shape
    capex, again = np.zeros((n, case.years + 1)), np.zeros((n, case.years + 1))
    works = np.zeros((case.years + 1, k), bool)  # year, measure
    for j, m in enumerate(site.measures):
        order, start, span = m.order_year - 1 + case.delay_years, first_year(m, case), life(m, case)
        if order <= case.years:
            capex[:, order] += chosen[:, j] * m.capex * case.capex
        for t in range(start, case.years + 1):
            works[t, j] = True
            if t > start and (t - start) % span == 0:  # worn out: replaced at the start of year t, paid at moment t - 1
                again[:, t - 1] += chosen[:, j] * m.replacement_cost * case.capex
    steady = not (case.growth or case.grid_change or case.price_change) and all(m.kind != "rooftop_pv" or not m.values["degradation_pct"] for m in site.measures)
    years, before = [], None
    for t in range(1, case.years + 1):
        if steady and before is not None and (works[t] == works[t - 1]).all():
            years.append(before)
            continue
        before = _year(site, chosen & works[t], case, t)
        years.append(before)
    return Effect(**{key: np.stack([y[key] for y in years], axis=1) for key in years[0]}, capex=capex, replacements=again)


def imbalance(site: Site, e: Effect) -> float:
    """Largest relative error of the four balances. It is rounding, or the model is wrong."""
    size = lambda x: np.maximum(np.abs(x), 1.0)
    use = np.abs(e.use - e.purchased - e.own_solar - e.self_used) / size(e.use)
    sun = np.abs(e.generation - e.self_used - e.exported - e.lost) / size(e.generation)
    steam = np.abs(e.boiler_gj - e.boiler_losses_gj + e.solar_heat_gj + e.heat_pump_gj - e.useful_gj - e.steam_losses_gj) / size(e.boiler_gj)
    signs = max(0.0, -min(float(x.min()) for x in (e.purchased, e.self_used, e.exported, e.lost, e.gas_m3, e.boiler_gj, e.useful_gj)))
    return float(max(use.max(), sun.max(), steam.max(), signs))


def base(site: Site, case: Case) -> Effect:
    """The same years without any measure: the base year repeated with the assumed growth. A reference, not a forecast."""
    return evaluate(replace(site, measures=()), np.zeros((1, 0), bool), case)
