"""
Deterministic GHG calculation library — GHG Protocol Corporate Standard, Scope 1 and Scope 2.

Pure functions over plain data: no HTTP, no database, no clock. All quantities are Decimal.
The same inputs always produce the same lines, totals and exceptions.

Rules enforced here (see docs/esg/ACCOUNTING_METHODOLOGY.md):
* Units are normalised to one canonical unit per activity type or rejected (UnitError).
* A factor is used only if APPROVED by the caller's selection, matches activity type, unit,
  region and validity dates. No factor → MISSING_FACTOR exception, never a default value. An explicitly
  selected location-based factor of another region blocks (SELECTED_FACTOR_OTHER_REGION); a Scope 1 one is flagged.
* Scope 2 location-based and market-based totals are separate. Market-based follows the Scope 2
  Guidance hierarchy: (1) contractual instruments that meet the Scope 2 Quality Criteria, applied by
  kWh; (2) a supplier-specific rate the record selects; (3) a residual mix; (4) otherwise the grid
  average, flagged MARKET_FALLBACK_GRID_AVERAGE and disclosed. A selection that skips an available
  higher level is MARKET_HIERARCHY_VIOLATION. Levels are chosen per activity month when a better level covers
  only part of a record. Purchased steam takes a selected supplier rate, otherwise its location-based rate
  (MARKET_FALLBACK_LOCATION_RATE). Market-based is None only if not even a grid average applies.
* Every Scope 2 electricity factor declares its kind. Location-based uses the grid AVERAGE
  emission rate only. Combined-margin factors (CDM Tool 07 project baselines) never produce a
  Scope 2 line: MARGIN_FACTOR_NOT_ALLOWED. The same rule is a database check constraint.
* Memo items (electricity export, on-site renewable and captive generation) are reported, never
  netted. Generator kWh are never also Scope 2: the generator's fuel is the Scope 1 line. A generator is
  identified by (facility, generator_ref): the same reference at two facilities is two generators.
* Natural gas on an energy basis: billed m3 × volume correction × GCV × NCV/GCV → GJ (NCV). No
  heating value → MISSING_HEATING_VALUE; a declared default heating value → HIGH_UNCERTAINTY.
* Refrigerants: mass balance × GWP of the methodology's GWP basis, where
  E = (stored_start − stored_end) + (purchased − returned_or_sold) + (equipment_charge_start − equipment_charge_end)
  and the equipment charge comes from the facility's dated equipment register. A negative balance is
  DATA_INCONSISTENT (blocking), never clamped to zero. Montreal Protocol gases (HCFCs) are reported
  separately, outside the Scope 1 total.
* Biomass: CH4 and N2O are Scope 1; biogenic CO2 is reported outside the scopes.
* Every line carries a data-quality grade and an uncertainty propagated with IPCC 2006 Vol. 1
  Ch. 3 Approach 1 (Eq. 3.1 for products, Eq. 3.2 for sums).
* Organizational boundary: operational control / financial control include 0 % or 100 %;
  equity share applies the equity percentage. A facility with dated ownership uses the ownership in force on
  the dates of each record (since 1.4; 1.3 applied one day-weighted share to the whole period). Days outside
  every span are days the organization did not hold the facility. A record that crosses a change of share blocks
  (OWNERSHIP_CHANGES_WITHIN_RECORD) until it is split; contradictory spans block (AMBIGUOUS_OWNERSHIP).
* Mixed GWP bases across factors used in one run are a blocking exception.
"""
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field, replace
from decimal import Decimal, ROUND_HALF_UP
import datetime as dt
from typing import Dict, List, Optional, Tuple

from . import gwp

METHODOLOGY_VERSION = "carbonos-ghg-scope12-1.4"

# activity_type -> (scope, canonical unit)
ACTIVITY_TYPES: Dict[str, Tuple[str, str]] = {
    "diesel": ("1", "L"),
    "petrol": ("1", "L"),
    "lpg": ("1", "kg"),
    "natural_gas": ("1", "m3"),
    "furnace_oil": ("1", "L"),
    "wood": ("1", "kg"),
    "solid_biomass": ("1", "kg"),
    "refrigerant": ("1", "kg"),
    "electricity": ("2", "kWh"),
    "purchased_steam": ("2", "GJ"),
}
# Reported separately; never added to or subtracted from inventory totals.
MEMO_ACTIVITY_TYPES: Dict[str, str] = {
    "electricity_export": "kWh",
    "onsite_renewable_generation": "kWh",
    "captive_generation_output": "kWh",
}
# Factor units accepted on an energy basis; the activity quantity is converted with a heating value.
ENERGY_BASIS_UNITS: Dict[str, str] = {"natural_gas": "GJ"}
# Biomass factors must be gas-level: biogenic CO2 is reported outside the scopes, never in Scope 1.
BIOMASS_TYPES = ("wood", "solid_biomass")
BOUNDARY_METHODS = ("operational_control", "financial_control", "equity_share")

FACTOR_KINDS = ("grid_average", "grid_combined_margin", "supplier_specific", "residual_mix")
# CDM Tool 07 margins answer "what does one added MWh displace?" for a project baseline, not
# "how carbon-intensive is the grid I draw from?", so they are never inventory factors.
MARGIN_FACTOR_KINDS = ("grid_combined_margin",)
FACTOR_KIND_ERRORS = ("MARGIN_FACTOR_NOT_ALLOWED", "UNKNOWN_FACTOR_KIND", "FACTOR_KIND_UNDECLARED",
                      "FACTOR_KIND_NOT_ALLOWED")
# Market-based Scope 2 (GHG Protocol Scope 2 Guidance, ch. 6). Level 1, contractual instruments, is applied first by kWh;
# the rest of each record takes the best of these factor levels, highest first.
MARKET_HIERARCHY = ("supplier_specific", "residual_mix", "grid_average")
ELECTRICITY_MARKET_LEVELS = ("contractual_instrument",) + MARKET_HIERARCHY
# Purchased steam has no grid: without a selected supplier rate its market-based line uses the location-based rate.
MARKET_LEVELS = ELECTRICITY_MARKET_LEVELS + ("location_rate",)
FALLBACK_LEVELS = ("grid_average", "location_rate")
_LEVEL_RANK = {level: rank for rank, level in enumerate(MARKET_LEVELS)}
# Applied by grid region without a selection. A supplier-specific rate belongs to a supply contract, which a grid region
# does not identify, so the record must select it (market_factor_id).
AUTO_MARKET_LEVELS = ("residual_mix", "grid_average")
MARKET_BLOCKING_ERRORS = FACTOR_KIND_ERRORS + ("MARKET_HIERARCHY_VIOLATION", "MARKET_FACTOR_OTHER_MARKET")
MARKET_ERROR_DETAILS = {
    "MARKET_HIERARCHY_VIOLATION": "The selected factor ranks below an available {level} rate (Scope 2 Guidance hierarchy)",
    "MARKET_FACTOR_OTHER_MARKET": "The selected factor is for another grid region; market-based inputs must come from "
                                  "the market where the electricity is used",
    "NO_GRID_AVERAGE_FALLBACK": "No qualifying instrument, supplier-specific rate or residual mix, and no grid-average "
                                "rate to fall back on",
    "AMBIGUOUS_FACTOR": "More than one approved {level} factor applies; select one (market_factor_id)",
}
INSTRUMENT_TYPES = ("energy_attribute_certificate", "power_purchase_agreement")
# Scope 2 Quality Criteria (Scope 2 Guidance, ch. 7) attested for every instrument with its evidence and approved by a
# second person: it conveys the emission rate of the generation, it is the only claim on that generation, it is retired
# or cancelled for the reporting entity, and it is issued and redeemed close to the consumption it covers. "Same market"
# is checked against the facility's grid region instead of attested. A power purchase agreement must also transfer
# every attribute to the reporting entity only.
QUALITY_CRITERIA = ("conveys_emission_rate", "unique_claim", "retired_for_entity", "vintage_close_to_consumption")
DIRECT_CONTRACT_CRITERIA = ("exclusive_transfer",)

DATA_QUALITY_GRADES = ("metered", "billed", "estimated", "default")
# CarbonOS defaults: half-width of the 95 % interval, in % of the value, used when a record states a
# grade but no uncertainty. Expert-judgement configuration informed by IPCC 2006 Vol. 2 Table 2.15;
# not IPCC values. A record's own uncertainty_pct always wins.
DEFAULT_ACTIVITY_UNCERTAINTY_PCT: Dict[str, Decimal] = {
    "metered": Decimal("2"), "billed": Decimal("2"), "estimated": Decimal("15"), "default": Decimal("30"),
}
# Captive generator plausibility bands (configurable): diesel L/kWh, gas engine MJ(NCV)/kWh.
GENERATOR_BANDS: Dict[str, Tuple[Decimal, Decimal, str]] = {
    "diesel": (Decimal("0.20"), Decimal("0.45"), "L/kWh"),
    "natural_gas": (Decimal("7.5"), Decimal("13.0"), "MJ/kWh"),
}

# unit -> (dimension, size in the dimension's base unit). Exact conversion constants only.
# cft is derived as (0.3048 m)^3 per cft * 1000 L/m3 (exact definition of international foot).
# Sm3 is standard cubic metre at 15 °C (288.15 K), 101.325 kPa (Petrobangla / ISO 13443 reference conditions).
# Nm3 is normal cubic metre at 0 °C (273.15 K), 101.325 kPa (DIN 1343 / ISO 2533 reference conditions),
# converted to standard conditions via ideal gas expansion ratio (288.15 / 273.15) * 1000 L.
UNITS: Dict[str, Tuple[str, Decimal]] = {
    "L": ("volume", Decimal("1")),
    "kL": ("volume", Decimal("1000")),
    "m3": ("volume", Decimal("1000")),
    "cft": ("volume", (Decimal("0.3048") ** 3) * Decimal("1000")),
    "ft3": ("volume", (Decimal("0.3048") ** 3) * Decimal("1000")),
    "Sm3": ("volume", Decimal("1000")),
    "Nm3": ("volume", (Decimal("288.15") / Decimal("273.15")) * Decimal("1000")),
    "US_gal": ("volume", Decimal("3.785411784")),
    "kg": ("mass", Decimal("1")),
    "t": ("mass", Decimal("1000")),
    "lb": ("mass", Decimal("0.45359237")),
    "MJ": ("energy", Decimal("1")),
    "GJ": ("energy", Decimal("1000")),
    "kWh": ("energy", Decimal("3.6")),
    "MWh": ("energy", Decimal("3600")),
}
# Heating value units → MJ per m3 (exact: IT kcal = 4.1868 kJ; IT Btu = 1055.05585262 J; ft3 = 0.028316846592 m3).
HEATING_VALUE_UNITS: Dict[str, Decimal] = {
    "MJ/m3": Decimal(1),
    "kcal/m3": Decimal("0.0041868"),
    "Btu/scf": Decimal("1055.05585262") / Decimal("0.028316846592") / Decimal(1000000),
}

KG_PRECISION = Decimal("0.000001")
TONNE_PRECISION = Decimal("0.001")
PCT_PRECISION = Decimal("0.01")


class UnitError(ValueError):
    pass


def canonical_unit(activity_type: str) -> str:
    if activity_type in ACTIVITY_TYPES:
        return ACTIVITY_TYPES[activity_type][1]
    if activity_type in MEMO_ACTIVITY_TYPES:
        return MEMO_ACTIVITY_TYPES[activity_type]
    raise UnitError(f"Unknown activity type '{activity_type}'")


def convert(quantity: Decimal, from_unit: str, to_unit: str) -> Decimal:
    """Convert quantity between compatible units defined in UNITS."""
    if from_unit == to_unit:
        return Decimal(quantity)
    if from_unit not in UNITS:
        raise UnitError(f"Unknown unit '{from_unit}'")
    if to_unit not in UNITS:
        raise UnitError(f"Unknown unit '{to_unit}'")
    if UNITS[from_unit][0] != UNITS[to_unit][0]:
        raise UnitError(f"Cannot convert between {UNITS[from_unit][0]} ({from_unit}) and {UNITS[to_unit][0]} ({to_unit})")
    q = Decimal(quantity)
    return q * UNITS[from_unit][1] / UNITS[to_unit][1]


def normalize(quantity: Decimal, unit: str, activity_type: str) -> Decimal:
    """Convert to the activity type's canonical unit, or raise UnitError."""
    target = canonical_unit(activity_type)
    if unit not in UNITS:
        raise UnitError(f"Unknown unit '{unit}'")
    if UNITS[unit][0] != UNITS[target][0]:
        raise UnitError(f"Unit '{unit}' cannot be converted to '{target}' for {activity_type}")
    if activity_type == "natural_gas" and unit not in ("m3", "Sm3", "Nm3", "cft", "ft3"):
        # Litres of gas are almost always a data-entry error; energy units need a heating value.
        raise UnitError("Natural gas must be entered in m3, Sm3, Nm3, or cft")
    q = Decimal(quantity)
    if q < 0:
        raise UnitError("Quantity must not be negative")
    return q * UNITS[unit][1] / UNITS[target][1]


def heating_value_mj_per_m3(value: Decimal, unit: str) -> Decimal:
    if unit not in HEATING_VALUE_UNITS:
        raise UnitError(f"Unknown heating value unit '{unit}'")
    return Decimal(value) * HEATING_VALUE_UNITS[unit]


def to_tonnes(kg: Decimal) -> Decimal:
    return (kg / Decimal(1000)).quantize(TONNE_PRECISION, rounding=ROUND_HALF_UP)


# --- uncertainty: IPCC 2006 Vol. 1 Ch. 3, Approach 1 ------------------------------------------

def combine_product(*pcts: Optional[Decimal]) -> Optional[Decimal]:
    """Eq. 3.1: uncertainty of a product of uncorrelated terms (all in %). None if any is unknown."""
    if any(p is None for p in pcts):
        return None
    return sum((Decimal(p) ** 2 for p in pcts), Decimal(0)).sqrt()


def combine_sum(terms: List[Tuple[Decimal, Optional[Decimal]]]) -> Optional[Decimal]:
    """Eq. 3.2: uncertainty (%) of a sum of uncorrelated (value, %) terms. None if unknown or total 0."""
    if any(p is None for _, p in terms):
        return None
    total = sum((v for v, _ in terms), Decimal(0))
    if total == 0:
        return None
    return sum(((Decimal(p) * v) ** 2 for v, p in terms), Decimal(0)).sqrt() / abs(total)


def _pct(p: Optional[Decimal]) -> Optional[Decimal]:
    return None if p is None else p.quantize(PCT_PRECISION, rounding=ROUND_HALF_UP)


# --- inputs ----------------------------------------------------------------------------------

@dataclass(frozen=True)
class Facility:
    id: str
    region: str
    operational_control: bool
    financial_control: bool
    equity_share_pct: Decimal
    legal_entity_id: Optional[str] = None


@dataclass(frozen=True)
class GasComponent:
    gas: str  # one of gwp.COMBUSTION_GASES
    kg_per_unit: Decimal
    uncertainty_pct: Optional[Decimal] = None


@dataclass(frozen=True)
class Factor:
    id: str
    version: int
    family: str
    activity_type: str
    unit: str  # denominator unit: the activity's canonical unit, or ENERGY_BASIS_UNITS for gas
    kgco2e_per_unit: Decimal
    region: str
    gwp_basis: str
    method: str  # "direct" (Scope 1), "location" or "market" (Scope 2)
    valid_from: dt.date
    valid_to: Optional[dt.date] = None
    kind: Optional[str] = None  # one of FACTOR_KINDS for Scope 2; None for Scope 1
    gases: Tuple[GasComponent, ...] = ()  # gas-level factor; CO2e is computed with gwp_basis
    uncertainty_pct: Optional[Decimal] = None  # used when there are no gas components


@dataclass(frozen=True)
class HeatingValue:
    gcv_mj_per_m3: Decimal  # gross calorific value at reference_conditions
    ncv_to_gcv: Decimal  # NCV/GCV ratio, stated by the certificate or a cited default
    reference_conditions: str  # e.g. "15 °C, 101.325 kPa"
    source: str  # certificate id or publication
    is_default: bool = False  # declared default, not a certificate → HIGH_UNCERTAINTY
    uncertainty_pct: Optional[Decimal] = None


@dataclass(frozen=True)
class MassBalance:
    """Refrigerant mass balance for one gas over the record's dates, kg:
    E = (stored_start − stored_end) + (purchased − returned_or_sold) + (equipment_charge_start − equipment_charge_end).
    Stored = gas held in cylinders, outside equipment. Equipment charge = total full (nameplate) charge of the units
    in service at the start and at the end, from the dated register. Filling a new unit from purchased gas or
    retiring a unit with full recovery nets to zero; a top-up after a leak is emitted."""
    stored_start_kg: Decimal
    stored_end_kg: Decimal
    purchased_kg: Decimal
    returned_or_sold_kg: Decimal
    equipment_charge_start_kg: Decimal = Decimal(0)
    equipment_charge_end_kg: Decimal = Decimal(0)
    recharged_kg: Optional[Decimal] = None  # register top-ups in the period: shown for review, not in the formula
    register_event_ids: Tuple[str, ...] = ()

    def signed_terms(self) -> List[Decimal]:
        return [self.stored_start_kg, -self.stored_end_kg, self.purchased_kg, -self.returned_or_sold_kg,
                self.equipment_charge_start_kg, -self.equipment_charge_end_kg]

    def net_kg(self) -> Decimal:
        return sum(self.signed_terms(), Decimal(0))

    def formula(self) -> str:
        return (f"(({self.stored_start_kg} − {self.stored_end_kg}) + ({self.purchased_kg} − {self.returned_or_sold_kg})"
                f" + ({self.equipment_charge_start_kg} − {self.equipment_charge_end_kg}))")


@dataclass(frozen=True)
class Activity:
    id: str
    facility_id: str
    activity_type: str
    quantity: Decimal  # canonical unit
    unit: str
    period_start: dt.date
    period_end: dt.date
    factor_id: Optional[str] = None  # explicit selection (location/direct)
    market_factor_id: Optional[str] = None  # explicit market-based instrument/supplier factor
    meter_ref: Optional[str] = None
    data_quality: Optional[str] = None  # one of DATA_QUALITY_GRADES
    uncertainty_pct: Optional[Decimal] = None  # activity data, half-width of 95 % interval
    generator_ref: Optional[str] = None  # facility-scoped generator (equipment register): fuel and output
    heating_value: Optional[HeatingValue] = None
    volume_correction: Decimal = Decimal(1)  # billed m3 → m3 at the heating value's reference conditions
    refrigerant: Optional[str] = None
    mass_balance: Optional[MassBalance] = None


@dataclass(frozen=True)
class Instrument:
    """A contractual instrument for one facility's grid electricity inside [applies_from, applies_to]: energy attribute
    certificates retired for the reporting entity (e.g. I-RECs) or a power purchase agreement conveying the generation's
    attributes. Used only if it meets every Scope 2 Quality Criterion and comes from the facility's market."""
    id: str
    facility_id: str
    instrument_type: str  # one of INSTRUMENT_TYPES
    ref: str  # certificate serial range or contract reference
    market: str  # grid region of the generating plant
    mwh: Decimal
    kg_per_kwh: Decimal  # emission rate of the generation it conveys: 0 for wind, solar, hydro
    applies_from: dt.date
    applies_to: dt.date
    criteria: Tuple[str, ...] = ()  # Scope 2 Quality Criteria attested with evidence (and approved)


@dataclass
class Line:
    activity_id: str
    facility_id: str
    scope: str
    method: str
    quantity: Decimal
    unit: str
    inclusion_share: Decimal
    factor_id: Optional[str]
    factor_version: Optional[int]
    factor_value: Decimal
    emissions_kg: Decimal
    formula: str
    data_quality: Optional[str] = None
    uncertainty_pct: Optional[Decimal] = None
    factor_ref: Optional[str] = None
    details: Dict[str, object] = field(default_factory=dict)


@dataclass
class Result:
    methodology_version: str
    boundary_method: str
    gwp_basis: str = gwp.DEFAULT_BASIS
    lines: List[Line] = field(default_factory=list)
    exceptions: List[dict] = field(default_factory=list)
    excluded: List[dict] = field(default_factory=list)
    memo: Dict[str, Decimal] = field(default_factory=dict)
    scope1_kg: Decimal = Decimal(0)
    scope2_location_kg: Decimal = Decimal(0)
    scope2_market_kg: Optional[Decimal] = None
    by_facility: Dict[str, Dict[str, Decimal]] = field(default_factory=dict)
    uncertainty: Dict[str, object] = field(default_factory=dict)

    @property
    def blocking(self) -> bool:
        return any(e["blocking"] for e in self.exceptions)


def inclusion_share(facility: Facility, boundary_method: str) -> Decimal:
    if boundary_method == "operational_control":
        return Decimal(1) if facility.operational_control else Decimal(0)
    if boundary_method == "financial_control":
        return Decimal(1) if facility.financial_control else Decimal(0)
    if boundary_method == "equity_share":
        pct = Decimal(facility.equity_share_pct)
        if not Decimal(0) <= pct <= Decimal(100):
            raise ValueError(f"Equity share for facility {facility.id} must be 0–100")
        return pct / Decimal(100)
    raise ValueError(f"Unknown boundary method '{boundary_method}'")


@dataclass(frozen=True)
class FacilityOwnershipPeriod:
    """Dated ownership and control of a facility; both dates are inclusive."""
    facility_id: str
    effective_from: dt.date
    effective_to: Optional[dt.date]
    operational_control: bool
    financial_control: bool
    equity_share_pct: Decimal


def activity_inclusion_share(a: Activity, facility: Facility, boundary_method: str,
                             ownership: Tuple["FacilityOwnershipPeriod", ...] = (),
                             ) -> Tuple[Optional[Decimal], Optional[str], str]:
    """(share, error code, detail) for one record, from the ownership in force on the record's own dates."""
    spans = [o for o in ownership if o.facility_id == facility.id]
    if not spans:
        return inclusion_share(facility, boundary_method), None, ""
    starts = {a.period_start}  # first day of every stretch with unchanged ownership
    for o in spans:
        if a.period_start < o.effective_from <= a.period_end:
            starts.add(o.effective_from)
        if o.effective_to is not None and a.period_start <= o.effective_to < a.period_end:
            starts.add(o.effective_to + dt.timedelta(days=1))
    history: List[Tuple[dt.date, Decimal]] = []
    for day in sorted(starts):
        shares = {inclusion_share(replace(facility, operational_control=o.operational_control,
                                          financial_control=o.financial_control,
                                          equity_share_pct=o.equity_share_pct), boundary_method)
                  for o in spans if o.effective_from <= day and (o.effective_to is None or day <= o.effective_to)}
        if len(shares) > 1:
            return None, "AMBIGUOUS_OWNERSHIP", f"Two ownership entries disagree on {day}; void the wrong one"
        share = shares.pop() if shares else Decimal(0)
        if not history or history[-1][1] != share:
            history.append((day, share))
    if len(history) > 1:
        return None, "OWNERSHIP_CHANGES_WITHIN_RECORD", (
            f"The {boundary_method} share changes on {', '.join(str(d) for d, _ in history[1:])}; "
            "split the record there using a meter reading or bill for each part")
    return history[0][1], None, ""


def activity_uncertainty(a: Activity) -> Optional[Decimal]:
    if a.uncertainty_pct is not None:
        return Decimal(a.uncertainty_pct)
    return DEFAULT_ACTIVITY_UNCERTAINTY_PCT.get(a.data_quality)


# --- factor selection --------------------------------------------------------------------------

def allowed_factor_kinds(activity_type: str, method: str) -> Tuple[Optional[str], ...]:
    """Factor kinds that may produce a line for this activity type and method (None = undeclared)."""
    if method == "direct":
        return (None,)
    if activity_type == "electricity":
        if method == "location":
            return ("grid_average",)
        return MARKET_HIERARCHY  # ranked by market_pieces; contractual instruments come before all three
    return (None, "supplier_specific")  # purchased steam has no grid; supplier or default rate


def factor_kind_error(f: Factor) -> Optional[str]:
    if f.kind in MARGIN_FACTOR_KINDS:
        return "MARGIN_FACTOR_NOT_ALLOWED"
    if f.kind is not None and f.kind not in FACTOR_KINDS:
        return "UNKNOWN_FACTOR_KIND"
    if f.kind not in allowed_factor_kinds(f.activity_type, f.method):
        return "FACTOR_KIND_UNDECLARED" if f.kind is None else "FACTOR_KIND_NOT_ALLOWED"
    return None


def _unit_ok(f: Factor, a: Activity) -> bool:
    return f.unit == a.unit or f.unit == ENERGY_BASIS_UNITS.get(a.activity_type)


def _applicable(f: Factor, a: Activity, method: str) -> bool:
    return (f.activity_type == a.activity_type and f.method == method and _unit_ok(f, a)
            and f.valid_from <= a.period_start and (f.valid_to is None or a.period_end <= f.valid_to))


def select_factor(a: Activity, region: str, method: str, factors: List[Factor],
                  explicit_id: Optional[str]) -> Tuple[Optional[Factor], Optional[str]]:
    """Returns (factor, error_code). Latest version per family; >1 family is ambiguous."""
    if explicit_id:
        f = next((f for f in factors if f.id == explicit_id), None)
        if f is None:
            return None, "SELECTED_FACTOR_NOT_APPROVED"
        if not _applicable(f, a, method):
            return None, "SELECTED_FACTOR_NOT_APPLICABLE"
        if method == "location" and f.region != region:  # a location-based rate is that of the grid where it is used
            return None, "SELECTED_FACTOR_OTHER_REGION"
        kind_error = factor_kind_error(f)
        return (None, kind_error) if kind_error else (f, None)
    candidates = [f for f in factors if _applicable(f, a, method) and f.region == region]
    eligible = [f for f in candidates if factor_kind_error(f) is None]
    if candidates and not eligible:
        return None, factor_kind_error(min(candidates, key=lambda f: f.id))
    latest: Dict[str, Factor] = {}
    for f in eligible:
        if f.family not in latest or f.version > latest[f.family].version:
            latest[f.family] = f
    if not latest:
        return None, "MISSING_FACTOR"
    if len(latest) > 1:
        return None, "AMBIGUOUS_FACTOR"
    return next(iter(latest.values())), None


def month_segments(a: Activity) -> List[Activity]:
    """Calendar-month pieces of an activity, quantity pro rata by days (uniform consumption assumed);
    the last piece takes the remainder so the pieces sum exactly to the activity."""
    days = Decimal((a.period_end - a.period_start).days + 1)
    pieces, start = [], a.period_start
    while start <= a.period_end:
        next_month = (start.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        end = min(next_month - dt.timedelta(days=1), a.period_end)
        pieces.append((start, end))
        start = end + dt.timedelta(days=1)
    out, allocated = [], Decimal(0)
    for i, (s, e) in enumerate(pieces):
        q = (a.quantity - allocated if i == len(pieces) - 1
             else (a.quantity * Decimal((e - s).days + 1) / days).quantize(Decimal("0.0000000001"), rounding=ROUND_HALF_UP))
        allocated += q
        out.append(replace(a, quantity=q, period_start=s, period_end=e))
    return out


def _one_month(a: Activity) -> bool:
    return (a.period_start.year, a.period_start.month) == (a.period_end.year, a.period_end.month)


def factor_pieces(a: Activity, region: str, method: str, factors: List[Factor],
                  explicit_id: Optional[str]) -> Tuple[List[Tuple[Activity, Factor]], Optional[str]]:
    """The factor for the whole record or, when no single factor covers its dates (e.g. a bill spanning the
    July fiscal-year change), one factor per activity month. An explicit selection is never split."""
    f, err = select_factor(a, region, method, factors, explicit_id)
    if not err:
        return [(a, f)], None
    if err != "MISSING_FACTOR" or explicit_id or _one_month(a):
        return [], err
    pieces = []
    for seg in month_segments(a):
        sf, serr = select_factor(seg, region, method, factors, None)
        if serr:
            return [], serr
        pieces.append((seg, sf))
    return pieces, None


# --- market-based hierarchy ------------------------------------------------------------------

def _level_for(a: Activity, region: str, factors: List[Factor], location_id: Optional[str]):
    """(pieces, error, level) at the best level applied without a selection, for the whole of `a`. The last level is
    the record's own location-based rate: 'grid_average' for electricity, 'location_rate' for purchased steam."""
    for kind in AUTO_MARKET_LEVELS:
        pieces, err = factor_pieces(a, region, "market", [f for f in factors if f.kind == kind], None)
        if err != "MISSING_FACTOR":
            return pieces, err, kind
    pieces, err = factor_pieces(a, region, "location", factors, location_id)
    if err:
        return [], "NO_GRID_AVERAGE_FALLBACK", None
    return pieces, None, "grid_average" if a.activity_type == "electricity" else "location_rate"


def _auto_market(a: Activity, region: str, factors: List[Factor], location_id: Optional[str]):
    """([(segment, factor, level)], error, best level) without a selection: the best level for the whole record or,
    when a better level covers only some of its activity months, each month's own best level."""
    pieces, err, level = _level_for(a, region, factors, location_id)
    whole = ([(s, f, level) for s, f in pieces], err, level)
    if err or level not in FALLBACK_LEVELS or _one_month(a):
        return whole
    split, best = [], level
    for seg in month_segments(a):
        seg_pieces, seg_err, seg_level = _level_for(seg, region, factors, location_id)
        if seg_err:
            return [], seg_err, seg_level
        split += [(s, f, seg_level) for s, f in seg_pieces]
        best = min(best, seg_level, key=_LEVEL_RANK.__getitem__)
    return (split, None, best) if best != level else whole


def market_pieces(a: Activity, region: str, factors: List[Factor], explicit_id: Optional[str],
                  location_id: Optional[str] = None
                  ) -> Tuple[List[Tuple[Activity, Factor, str]], Optional[str], Optional[str]]:
    """Market-based pieces [(segment, factor, level)] for the quantity no instrument covers: (pieces, error, level)."""
    if not explicit_id:
        invalid = sorted((f for f in factors if f.region == region and _applicable(f, a, "market")
                          and factor_kind_error(f)), key=lambda f: f.id)
        if invalid:
            return [], factor_kind_error(invalid[0]), None
        return _auto_market(a, region, factors, location_id)
    pieces, err = factor_pieces(a, region, "market", factors, explicit_id)
    if err:
        return [], err, None
    chosen = pieces[0][1]
    if chosen.region != region:
        return [], "MARKET_FACTOR_OTHER_MARKET", chosen.kind
    level = chosen.kind or "supplier_specific"  # purchased steam: its market factor is the supplier's rate
    best = _auto_market(a, region, factors, location_id)[2]
    if best is not None and _LEVEL_RANK[level] > _LEVEL_RANK[best]:
        return [], "MARKET_HIERARCHY_VIOLATION", best
    return [(s, f, level) for s, f in pieces], None, level


def _unselected_supplier_rate(a: Activity, region: str, factors: List[Factor]) -> bool:
    return any(f.kind == "supplier_specific" and f.region == region and _applicable(f, a, "market") for f in factors)


def instrument_ref_key(ref: str) -> str:
    """Comparison form of a certificate or contract reference: NFKC, case-folded, without whitespace."""
    return "".join(unicodedata.normalize("NFKC", ref).casefold().split())


def instrument_failures(inst: Instrument, facility: Optional[Facility]) -> List[str]:
    """Scope 2 Quality Criteria the instrument does not meet; empty when it may be used."""
    if inst.instrument_type not in INSTRUMENT_TYPES:
        return [f"instrument type '{inst.instrument_type}'"]
    required = QUALITY_CRITERIA + (DIRECT_CONTRACT_CRITERIA if inst.instrument_type == "power_purchase_agreement" else ())
    failures = [c for c in required if c not in inst.criteria]
    if facility is None or inst.market != facility.region:
        failures.append("same_market")
    return failures


def allocate_instruments(instruments: List[Instrument], records: List[Activity]
                         ) -> Tuple[Dict[str, List[Tuple[Instrument, Decimal]]], Dict[str, Decimal]]:
    """Level 1: usable instruments over grid electricity records in date order. A record takes an instrument's kWh only
    at the same facility and wholly inside the instrument's dates; no kWh is applied twice.
    Returns (record id → [(instrument, kWh)], instrument id → kWh left)."""
    left = {i.id: i.mwh * Decimal(1000) for i in instruments}
    allocation: Dict[str, List[Tuple[Instrument, Decimal]]] = defaultdict(list)
    for a in sorted(records, key=lambda r: (r.period_start, r.id)):
        need = a.quantity
        for inst in instruments:
            if need <= 0:
                break
            if (inst.facility_id == a.facility_id and left[inst.id] > 0
                    and inst.applies_from <= a.period_start and a.period_end <= inst.applies_to):
                kwh = min(left[inst.id], need)
                left[inst.id] -= kwh
                need -= kwh
                allocation[a.id].append((inst, kwh))
    return dict(allocation), left


# --- line arithmetic ---------------------------------------------------------------------------

def factor_quantity(a: Activity, f: Factor) -> Tuple[Optional[Decimal], Dict[str, object], Optional[str]]:
    """Activity quantity in the factor's unit: (quantity, trace details, error code)."""
    if f.unit == a.unit:
        return a.quantity, {}, None
    hv = a.heating_value
    if hv is None:
        return None, {}, "MISSING_HEATING_VALUE"
    standard_m3 = a.quantity * Decimal(a.volume_correction)
    gj = standard_m3 * Decimal(hv.gcv_mj_per_m3) * Decimal(hv.ncv_to_gcv) / Decimal(1000)
    return gj, {"billed_m3": a.quantity, "volume_correction": Decimal(a.volume_correction),
                "standard_m3": standard_m3, "gcv_mj_per_m3": Decimal(hv.gcv_mj_per_m3),
                "ncv_to_gcv": Decimal(hv.ncv_to_gcv), "energy_gj_ncv": gj,
                "heating_value_source": hv.source, "reference_conditions": hv.reference_conditions,
                "heating_value_is_default": hv.is_default}, None


def factor_emissions(f: Factor, qty: Decimal) -> Tuple[Decimal, Dict[str, Decimal], Decimal, Optional[Decimal]]:
    """(kg CO2e in scope, kg per gas, biogenic CO2 kg, factor uncertainty %) for qty in the factor's unit."""
    if not f.gases:
        return qty * f.kgco2e_per_unit, {}, Decimal(0), f.uncertainty_pct
    co2e, gases, biogenic, terms = Decimal(0), {}, Decimal(0), []
    for g in f.gases:
        kg = qty * g.kg_per_unit
        gases[g.gas] = kg
        if g.gas == gwp.BIOGENIC:
            biogenic += kg
            continue
        e = kg * gwp.GWP100[f.gwp_basis][g.gas]
        co2e += e
        terms.append((e, g.uncertainty_pct))
    return co2e, gases, biogenic, combine_sum(terms)


def gas_factor_co2e(gases: Tuple[GasComponent, ...], basis: str) -> Decimal:
    """kg CO2e per unit of a gas-level factor (biogenic CO2 excluded)."""
    return sum((g.kg_per_unit * gwp.GWP100[basis][g.gas] for g in gases if g.gas != gwp.BIOGENIC), Decimal(0))


# --- calculation -------------------------------------------------------------------------------

def _gwp_basis(factors: List[Factor], requested: Optional[str]) -> str:
    if requested:
        return requested
    bases = {f.gwp_basis for f in factors}
    return bases.pop() if len(bases) == 1 else gwp.DEFAULT_BASIS


def calculate(activities: List[Activity], facilities: Dict[str, Facility], factors: List[Factor],
              boundary_method: str, gwp_basis: Optional[str] = None,
              generator_bands: Optional[Dict[str, Tuple[Decimal, Decimal, str]]] = None,
              instruments: Optional[List[Instrument]] = None,
              ownership: Tuple[FacilityOwnershipPeriod, ...] = ()) -> Result:
    """Calculate Scope 1 and Scope 2 for approved activities. `factors` and `instruments` must be APPROVED only."""
    if boundary_method not in BOUNDARY_METHODS:
        raise ValueError(f"Unknown boundary method '{boundary_method}'")
    basis = _gwp_basis(factors, gwp_basis)
    res = Result(methodology_version=METHODOLOGY_VERSION, boundary_method=boundary_method, gwp_basis=basis)
    market_complete = True
    has_scope2 = False
    gwp_bases = {gwp_basis} if gwp_basis else set()  # an explicit inventory basis must match every factor
    acts = sorted(activities, key=lambda x: x.id)
    captive_meters = {(a.facility_id, a.meter_ref) for a in acts
                      if a.activity_type == "captive_generation_output" and a.meter_ref}

    def captive(a):  # electricity from a captive generator: its fuel is the Scope 1 line, never also Scope 2
        return bool(a.generator_ref) or (a.facility_id, a.meter_ref) in captive_meters

    shares = {a.id: activity_inclusion_share(a, facilities[a.facility_id], boundary_method, ownership)
              for a in acts if a.facility_id in facilities}
    instruments = sorted(instruments or [], key=lambda i: (i.applies_from, i.id))
    failures: Dict[str, List[str]] = {}
    claimed: Dict[Tuple[str, str], str] = {}
    for inst in instruments:
        first = claimed.setdefault((inst.instrument_type, instrument_ref_key(inst.ref)), inst.id)
        duplicate = [f"unique_claim (same reference as {first})"] if first != inst.id else []
        failures[inst.id] = instrument_failures(inst, facilities.get(inst.facility_id)) + duplicate
    allocation, unused_kwh = allocate_instruments(
        [i for i in instruments if not failures[i.id]],
        [a for a in acts if a.activity_type == "electricity" and a.facility_id in facilities
         and a.unit == canonical_unit(a.activity_type)
         and shares[a.id][0] and not captive(a)])

    def exception(code, activity, blocking=True, detail=""):
        res.exceptions.append({"code": code, "activity_id": activity.id, "facility_id": activity.facility_id,
                               "activity_type": activity.activity_type, "blocking": blocking, "detail": detail})

    def memo_add(key, value):
        res.memo[key] = res.memo.get(key, Decimal(0)) + value

    def record(a, fac, scope, method, line):
        line.emissions_kg = line.emissions_kg.quantize(KG_PRECISION, rounding=ROUND_HALF_UP)
        line.data_quality = a.data_quality
        res.lines.append(line)
        bucket = res.by_facility.setdefault(fac.id, {"scope1_kg": Decimal(0), "scope2_location_kg": Decimal(0),
                                                     "scope2_market_kg": Decimal(0)})
        bucket["scope1_kg" if scope == "1" else f"scope2_{method}_kg"] += line.emissions_kg
        return line.emissions_kg

    def factor_line(a, fac, scope, method, f, share):
        qty, details, err = factor_quantity(a, f)
        if err:
            exception(err, a, detail="Gas on an energy basis needs a distributor/Petrobangla heating value")
            return None
        if a.activity_type in BIOMASS_TYPES and not f.gases:
            exception("BIOMASS_FACTOR_NEEDS_GASES", a, detail=f"{f.id} is CO2e-only; biogenic CO2 would enter Scope 1")
            return None
        if any(g.gas != gwp.BIOGENIC and gwp.gas_gwp(g.gas, f.gwp_basis) is None for g in f.gases):
            exception("UNSUPPORTED_GWP_BASIS", a, detail=f"{f.id}: {f.gwp_basis}")
            return None
        kg, gases, biogenic, f_unc = factor_emissions(f, qty)
        hv = a.heating_value if details else None
        act_unc = combine_product(activity_uncertainty(a), hv.uncertainty_pct) if hv else activity_uncertainty(a)
        if hv is not None and hv.is_default:
            exception("HIGH_UNCERTAINTY", a, blocking=False,
                      detail=f"Declared default heating value used ({hv.source}); replace with a certificate")
        if gases:
            details = {**details, "gases_kg": {g: (v * share).quantize(KG_PRECISION, rounding=ROUND_HALF_UP)
                                               for g, v in gases.items()}}
        if biogenic:
            memo_add("biogenic_co2_kg", (biogenic * share).quantize(KG_PRECISION, rounding=ROUND_HALF_UP))
        energy = (f" ({details['energy_gj_ncv'].quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)} GJ NCV)"
                  if "energy_gj_ncv" in details else "")
        value = gas_factor_co2e(f.gases, f.gwp_basis) if f.gases else f.kgco2e_per_unit
        gwp_bases.add(f.gwp_basis)
        kg_line = kg * share
        return Line(
            activity_id=a.id, facility_id=a.facility_id, scope=scope, method=method, quantity=a.quantity,
            unit=a.unit, inclusion_share=share, factor_id=f.id, factor_version=f.version, factor_value=value,
            emissions_kg=kg_line,
            formula=(f"{a.quantity} {a.unit}{energy} × {value} kgCO2e/{f.unit} × {share} share = "
                     f"{kg_line.quantize(KG_PRECISION, rounding=ROUND_HALF_UP)} kgCO2e"),
            uncertainty_pct=_pct(combine_product(act_unc, f_unc)), details=details)

    def add(a, fac, scope, method, f, share):
        line = factor_line(a, fac, scope, method, f, share)
        return None if line is None else record(a, fac, scope, method, line)

    def add_pieces(a, fac, scope, method, pieces, share, levels=None):
        total = Decimal(0)
        for i, (seg, f) in enumerate(pieces):
            line = factor_line(seg, fac, scope, method, f, share)
            if line is None:
                continue
            if len(pieces) > 1:
                line.details = {**line.details, "month_segment": f"{seg.period_start}..{seg.period_end}"}
            if levels:
                line.details = {**line.details, "market_level": levels[i]}
            total += record(seg, fac, scope, method, line)
        return total

    def instrument_line(a, fac, inst, kwh, share):
        kg = kwh * inst.kg_per_kwh * share
        return record(a, fac, "2", "market", Line(
            activity_id=a.id, facility_id=a.facility_id, scope="2", method="market", quantity=kwh, unit="kWh",
            inclusion_share=share, factor_id=None, factor_version=None, factor_value=inst.kg_per_kwh, emissions_kg=kg,
            formula=(f"{kwh} kWh × {inst.kg_per_kwh} kgCO2e/kWh ({inst.instrument_type} {inst.ref}) × {share} share = "
                     f"{kg.quantize(KG_PRECISION, rounding=ROUND_HALF_UP)} kgCO2e"),
            factor_ref=f"{inst.instrument_type} {inst.ref}", uncertainty_pct=_pct(activity_uncertainty(a)),
            details={"market_level": "contractual_instrument", "instrument_id": inst.id}))

    def refrigerant_line(a, fac, share):
        if a.mass_balance is None or not a.refrigerant:
            exception("MISSING_MASS_BALANCE", a, detail="Refrigerant needs stored, purchased and returned/sold kg")
            return
        mb = a.mass_balance
        net = mb.net_kg()
        if net < 0:  # never clamped to zero: a missing invoice or a wrong count must be found and fixed
            exception("DATA_INCONSISTENT", a, detail=f"Mass balance {mb.formula()} = {net} kg is negative: check stock "
                                                     "counts, purchase and return records and the equipment register")
            return
        value, montreal = gwp.refrigerant_gwp(a.refrigerant, basis)
        if value is None:
            exception("UNKNOWN_REFRIGERANT_OR_GWP_BASIS", a, detail=f"{a.refrigerant} / {basis}")
            return
        kg = (net * value * share).quantize(KG_PRECISION, rounding=ROUND_HALF_UP)
        if montreal:
            memo_add("montreal_protocol_gases_kgco2e", kg)
            res.excluded.append({"activity_id": a.id, "facility_id": fac.id,
                                 "reason": f"{a.refrigerant} is a Montreal Protocol gas: reported separately"})
            return
        u = activity_uncertainty(a)
        unc = combine_sum([(t, u) for t in mb.signed_terms()]) if net else None
        gwp_bases.add(basis)
        res.scope1_kg += record(a, fac, "1", "direct", Line(
            activity_id=a.id, facility_id=a.facility_id, scope="1", method="direct", quantity=net, unit="kg",
            inclusion_share=share, factor_id=None, factor_version=None, factor_value=value, emissions_kg=kg,
            formula=(f"{mb.formula()} kg {a.refrigerant} × GWP {value} ({basis}) × {share} share = {kg} kgCO2e"),
            factor_ref=f"IPCC {basis} GWP-100 {a.refrigerant}", uncertainty_pct=_pct(unc),
            details={"refrigerant": a.refrigerant, "net_kg": net, "stored_start_kg": mb.stored_start_kg,
                     "stored_end_kg": mb.stored_end_kg, "purchased_kg": mb.purchased_kg,
                     "returned_or_sold_kg": mb.returned_or_sold_kg,
                     "equipment_charge_start_kg": mb.equipment_charge_start_kg,
                     "equipment_charge_end_kg": mb.equipment_charge_end_kg, "recharged_kg": mb.recharged_kg,
                     "register_event_ids": list(mb.register_event_ids)}))

    for a in acts:
        fac = facilities.get(a.facility_id)
        if fac is None:
            exception("UNKNOWN_FACILITY", a)
            continue
        if a.activity_type in MEMO_ACTIVITY_TYPES:
            memo_add(a.activity_type, a.quantity)
            continue
        if a.activity_type not in ACTIVITY_TYPES:
            exception("UNKNOWN_ACTIVITY_TYPE", a)
            continue
        if a.unit != canonical_unit(a.activity_type):
            exception("NON_CANONICAL_UNIT", a, detail=a.unit)
            continue

        share, share_error, share_detail = shares[a.id]
        if share_error:
            exception(share_error, a, detail=share_detail)
            continue
        if share == 0:
            res.excluded.append({"activity_id": a.id, "facility_id": fac.id,
                                 "reason": f"Facility outside {boundary_method} boundary"})
            continue

        scope = ACTIVITY_TYPES[a.activity_type][0]
        if a.activity_type == "refrigerant":
            refrigerant_line(a, fac, share)
            continue
        if scope == "1":
            pieces, err = factor_pieces(a, fac.region, "direct", factors, a.factor_id)
            if err:
                exception(err, a)
            elif a.factor_id and pieces[0][1].region != fac.region:
                exception("SELECTED_FACTOR_OTHER_REGION", a, blocking=False,
                          detail=f"{a.factor_id} is for region {pieces[0][1].region}; the facility is in {fac.region}")
            res.scope1_kg += add_pieces(a, fac, "1", "direct", pieces, share)
            continue

        # Captive generator output is a memo item; its fuel is already Scope 1. Never also Scope 2.
        if a.activity_type == "electricity" and captive(a):
            exception("DOUBLE_COUNTED_ELECTRICITY", a,
                      detail="Electricity from a captive generator is not Scope 2; its fuel is the Scope 1 line")
            continue

        # Scope 2: location-based always required; market-based only from explicit/approved inputs.
        pieces, err = factor_pieces(a, fac.region, "location", factors, a.factor_id)
        if err:
            exception(err, a)
        res.scope2_location_kg += add_pieces(a, fac, "2", "location", pieces, share)
        # Market-based for every Scope 2 record (Scope 2 Guidance hierarchy); instruments cover grid electricity only.
        has_scope2 = True
        covered = Decimal(0)
        for inst, kwh in allocation.get(a.id, []):  # level 1: contractual instruments
            covered += kwh
            res.scope2_market_kg = (res.scope2_market_kg or Decimal(0)) + instrument_line(a, fac, inst, kwh, share)
        if covered and covered == a.quantity:
            continue
        rest = replace(a, quantity=a.quantity - covered)
        m_pieces, merr, level = market_pieces(rest, fac.region, factors, a.market_factor_id, a.factor_id)
        if merr:
            market_complete = False
            blocking = merr in MARKET_BLOCKING_ERRORS
            detail = MARKET_ERROR_DETAILS.get(merr, "" if blocking else "{error}: the selected market factor "
                                              "cannot be used").format(level=level, error=merr)
            exception(merr if blocking else "MISSING_MARKET_BASED_INPUT", a, blocking=blocking, detail=detail)
            continue
        res.scope2_market_kg = (res.scope2_market_kg or Decimal(0)) + add_pieces(
            rest, fac, "2", "market", [(s, f) for s, f, _ in m_pieces], share, [lv for _, _, lv in m_pieces])
        fallback = sum((s.quantity for s, _, lv in m_pieces if lv in FALLBACK_LEVELS), Decimal(0))
        if fallback and a.activity_type == "electricity":
            exception("MARKET_FALLBACK_GRID_AVERAGE", a, blocking=False,
                      detail=f"{fallback} kWh: no qualifying contractual instrument, supplier-specific rate or "
                             "residual mix applies, so the grid-average rate is used and disclosed")
        elif fallback:
            exception("MARKET_FALLBACK_LOCATION_RATE", a, blocking=False,
                      detail=f"{fallback} {a.unit}: no supplier-specific rate is selected, so the location-based "
                             "rate is used and disclosed")
        if not a.market_factor_id and _unselected_supplier_rate(rest, fac.region, factors):
            exception("SUPPLIER_RATE_NOT_SELECTED", a, blocking=False,
                      detail="An approved supplier-specific rate exists for this grid region; select it "
                             "(market_factor_id) if this supply is bought under that contract")

    if has_scope2 and not market_complete:
        res.scope2_market_kg = None  # partial market-based totals are never reported as complete
        for bucket in res.by_facility.values():
            bucket["scope2_market_kg"] = None
    if len(gwp_bases) == 1:
        res.gwp_basis = next(iter(gwp_bases))  # report the basis actually used, not one inferred from loaded factors
    if len(gwp_bases) > 1:
        res.exceptions.append({"code": "MIXED_GWP_BASIS", "activity_id": None, "facility_id": None,
                               "activity_type": None, "blocking": True, "detail": ", ".join(sorted(gwp_bases))})
    _generator_checks(acts, res, generator_bands or GENERATOR_BANDS)
    for inst in instruments:  # level-1 instruments not used, or not fully used, for the preparer and the verifier
        if failures[inst.id]:
            code, detail = "INSTRUMENT_FAILS_QUALITY_CRITERIA", (
                f"{inst.ref} is not used; not met: {', '.join(failures[inst.id])}")
        elif unused_kwh[inst.id] > 0:
            code, detail = "INSTRUMENT_KWH_UNUSED", (
                f"{inst.ref}: {unused_kwh[inst.id]} of {inst.mwh * Decimal(1000)} kWh not applied (no grid electricity "
                "at this facility inside its dates); they are not claimed")
        else:
            continue
        res.exceptions.append({"code": code, "activity_id": None, "facility_id": inst.facility_id,
                               "activity_type": "electricity", "blocking": False, "detail": detail})
    for a in acts:  # appended last so blocking calculation exceptions keep their order
        if a.data_quality is None:
            exception("DATA_QUALITY_UNGRADED", a, blocking=False, detail="Grade the record: metered/billed/estimated/default")
        elif a.data_quality not in DATA_QUALITY_GRADES:
            exception("UNKNOWN_DATA_QUALITY", a, detail=a.data_quality)
    res.uncertainty = uncertainty_summary(res)
    return res


def _generator_checks(acts: List[Activity], res: Result, bands: Dict[str, Tuple[Decimal, Decimal, str]]):
    """Specific fuel consumption per captive generator must fall inside the configured band. Generators are keyed
    by (facility, generator_ref), so 'G1' at two facilities is two generators; output without fuel is reported."""
    gas_mj = defaultdict(Decimal)  # natural gas energy per record, over all of its month segments
    for l in res.lines:
        if l.scope == "1" and "energy_gj_ncv" in l.details:
            gas_mj[l.activity_id] += l.details["energy_gj_ncv"] * Decimal(1000)
    fuel = defaultdict(lambda: defaultdict(Decimal))
    fuelled = set()  # generators with any fuel record, converted or not
    output = defaultdict(Decimal)
    for a in acts:
        if not a.generator_ref:
            continue
        gen = (a.facility_id, a.generator_ref)
        if a.activity_type == "captive_generation_output":
            output[gen] += a.quantity
            continue
        fuelled.add(gen)
        if a.activity_type == "diesel":
            fuel[gen]["diesel"] += a.quantity
        elif a.activity_type == "natural_gas" and a.id in gas_mj:
            fuel[gen]["natural_gas"] += gas_mj[a.id]  # MJ
        elif a.activity_type not in bands:
            fuel[gen][a.activity_type] += a.quantity

    def flag(code, gen, kind, blocking, detail):
        res.exceptions.append({"code": code, "activity_id": None, "facility_id": gen[0], "activity_type": kind,
                               "blocking": blocking, "detail": f"Generator {gen[1]}: {detail}"})

    for gen in sorted(set(output) - fuelled):
        flag("GENERATOR_FUEL_MISSING", gen, "captive_generation_output", False,
             f"{output[gen]} kWh output but no fuel record; its Scope 1 fuel may be missing")
    for gen in sorted(fuel):
        for kind, amount in sorted(fuel[gen].items()):
            if kind not in bands:
                flag("GENERATOR_BAND_NOT_CONFIGURED", gen, kind, False, f"no plausibility band for {kind}")
                continue
            low, high, unit = bands[kind]
            if not output[gen]:
                flag("GENERATOR_OUTPUT_MISSING", gen, kind, False, f"no captive_generation_output kWh to check {unit}")
                continue
            ratio = (amount / output[gen]).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            if not low <= ratio <= high:
                flag("GENERATOR_EFFICIENCY_OUT_OF_BAND", gen, kind, True, f"{ratio} {unit} outside {low}–{high} {unit}")


def uncertainty_summary(res: Result) -> Dict[str, object]:
    """IPCC 2006 Vol. 1 Ch. 3 Approach 1 (Eq. 3.2) per total, without the large-uncertainty correction."""
    def summarize(lines: List[Line]):
        total = sum((l.emissions_kg for l in lines), Decimal(0))
        known = [l for l in lines if l.uncertainty_pct is not None]
        covered = sum((l.emissions_kg for l in known), Decimal(0))
        return {
            "uncertainty_pct": _pct(combine_sum([(l.emissions_kg, l.uncertainty_pct) for l in known])),
            "coverage_pct": _pct(covered / total * 100) if total else None,
            "lines_without_uncertainty": len(lines) - len(known),
        }
    pick = lambda scope, method: [l for l in res.lines if l.scope == scope and l.method == method]
    return {
        "approach": "IPCC 2006 Vol. 1 Ch. 3 Approach 1 (Eq. 3.1, 3.2); 95 % half-width in % of the total",
        "scope1": summarize(pick("1", "direct")),
        "scope2_location": summarize(pick("2", "location")),
        "scope2_market": summarize(pick("2", "market")) if res.scope2_market_kg is not None else None,
    }


# GRI 302-1 Fuel Net Calorific Values (MJ per canonical unit):
# Primary source: IPCC 2006 Guidelines Vol. 2 Ch. 1 Table 1.2 (TJ/Gg NCV) with API/IEA standard liquid densities.
FUEL_NCV_MJ_PER_UNIT: Dict[str, Tuple[Decimal, str]] = {
    "diesel": (Decimal("36.335"), "non_renewable_fuel"),    # 43.0 TJ/Gg * 0.845 kg/L
    "petrol": (Decimal("33.0035"), "non_renewable_fuel"),   # 44.3 TJ/Gg * 0.745 kg/L
    "lpg": (Decimal("47.3"), "non_renewable_fuel"),         # 47.3 TJ/Gg
    "furnace_oil": (Decimal("38.784"), "non_renewable_fuel"),  # 40.4 TJ/Gg * 0.960 kg/L
    "wood": (Decimal("15.6"), "renewable_biomass"),         # IPCC Vol. 2 Table 1.2 dry wood
    "solid_biomass": (Decimal("15.6"), "renewable_biomass"),
}
DEFAULT_GAS_NCV_MJ_PER_M3 = Decimal("38.0")


def energy_consumption_summary(
    activities: List[Activity],
    facilities: Dict[str, Facility],
    boundary_method: str,
    ownership: Tuple[FacilityOwnershipPeriod, ...] = (),
) -> Dict[str, object]:
    """
    GRI 302-1 deterministic energy consumption summary within the organization (GJ and MWh).
    Converts fuels via Net Calorific Values (IPCC 2006 Vol. 2 Ch. 1 Table 1.2 / verified gas certificates),
    electricity via 0.0036 GJ/kWh, and purchased steam directly in GJ.
    Captive generator fuels are included once via fuel input; generator output & exported power are memo items.
    """
    if boundary_method not in BOUNDARY_METHODS:
        raise ValueError(f"Unknown boundary_method '{boundary_method}'")

    buckets = {
        "non_renewable_fuel_gj": Decimal(0),
        "renewable_biomass_gj": Decimal(0),
        "electricity_purchased_gj": Decimal(0),
        "steam_purchased_gj": Decimal(0),
        "onsite_renewable_generation_gj": Decimal(0),
        "electricity_export_gj": Decimal(0),
    }
    uses_default_gas_ncv = False

    for a in activities:
        fac = facilities.get(a.facility_id)
        if fac is None:
            continue
        share = activity_inclusion_share(a, fac, boundary_method, ownership)[0]
        if not share:  # outside the boundary, or blocked by calculate()
            continue
        qty = Decimal(a.quantity) * share

        if a.activity_type == "natural_gas":
            if a.heating_value is not None:
                gj = qty * a.volume_correction * a.heating_value.gcv_mj_per_m3 * a.heating_value.ncv_to_gcv / Decimal(1000)
                if a.heating_value.is_default:
                    uses_default_gas_ncv = True
            else:
                gj = qty * a.volume_correction * DEFAULT_GAS_NCV_MJ_PER_M3 / Decimal(1000)
                uses_default_gas_ncv = True
            buckets["non_renewable_fuel_gj"] += gj
        elif a.activity_type in FUEL_NCV_MJ_PER_UNIT:
            mj_per_unit, kind = FUEL_NCV_MJ_PER_UNIT[a.activity_type]
            buckets[f"{kind}_gj"] += qty * mj_per_unit / Decimal(1000)
        elif a.activity_type == "electricity":
            buckets["electricity_purchased_gj"] += qty * Decimal("0.0036")
        elif a.activity_type == "purchased_steam":
            buckets["steam_purchased_gj"] += qty
        elif a.activity_type == "onsite_renewable_generation":
            buckets["onsite_renewable_generation_gj"] += qty * Decimal("0.0036")
        elif a.activity_type == "electricity_export":
            buckets["electricity_export_gj"] += qty * Decimal("0.0036")

    total_gj = (
        buckets["non_renewable_fuel_gj"]
        + buckets["renewable_biomass_gj"]
        + buckets["electricity_purchased_gj"]
        + buckets["steam_purchased_gj"]
    )
    total_mwh = (total_gj / Decimal("3.6")).quantize(TONNE_PRECISION, rounding=ROUND_HALF_UP)

    return {
        "standard": "GRI 302-1 (Net Calorific Value basis)",
        "source_citation": "IPCC 2006 Guidelines Vol. 2 Ch. 1 Table 1.2 (NCV) + approved gas heating certificates",
        "non_renewable_fuel_gj": buckets["non_renewable_fuel_gj"].quantize(TONNE_PRECISION, rounding=ROUND_HALF_UP),
        "renewable_biomass_gj": buckets["renewable_biomass_gj"].quantize(TONNE_PRECISION, rounding=ROUND_HALF_UP),
        "electricity_purchased_gj": buckets["electricity_purchased_gj"].quantize(TONNE_PRECISION, rounding=ROUND_HALF_UP),
        "steam_purchased_gj": buckets["steam_purchased_gj"].quantize(TONNE_PRECISION, rounding=ROUND_HALF_UP),
        "total_energy_gj": total_gj.quantize(TONNE_PRECISION, rounding=ROUND_HALF_UP),
        "total_energy_mwh": total_mwh,
        "onsite_renewable_generation_gj": buckets["onsite_renewable_generation_gj"].quantize(TONNE_PRECISION, rounding=ROUND_HALF_UP),
        "electricity_export_gj": buckets["electricity_export_gj"].quantize(TONNE_PRECISION, rounding=ROUND_HALF_UP),
        "uses_default_gas_ncv": uses_default_gas_ncv,
    }


# --- Scope 3 (GHG Protocol Corporate Value Chain Standard, Categories 1–15) -------------------

SCOPE3_CATEGORIES: Dict[str, str] = {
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
SCOPE3_METHODS = ("supplier_specific", "hybrid", "average_data", "spend_based")
DEFAULT_SCOPE3_UNCERTAINTY_PCT: Dict[str, Decimal] = {
    "supplier_specific": Decimal("10"),
    "hybrid": Decimal("20"),
    "average_data": Decimal("35"),
    "spend_based": Decimal("50"),
}


def time_weighted_inclusion_share(
    facility: Facility,
    boundary_method: str,
    period_start: dt.date,
    period_end: dt.date,
    ownership_history: List[FacilityOwnershipPeriod] = (),
) -> Decimal:
    """
    Methodology 1.3 and earlier only, kept so that reports locked under it can be reproduced. Since 1.4 each record
    uses the ownership in force on its own dates: see activity_inclusion_share.

    Computes exact day-proportioned organizational inclusion share across [period_start, period_end]
    from dated ownership spans (M&A acquisitions/divestments), falling back to current-state Facility
    flags when no dated ownership spans cover this facility.
    """
    spans = [o for o in ownership_history if o.facility_id == facility.id]
    if not spans:
        return inclusion_share(facility, boundary_method)

    total_days = (period_end - period_start).days + 1
    if total_days <= 0:
        return Decimal(0)

    weighted_days = Decimal(0)
    for o in spans:
        span_end = o.effective_to or period_end
        overlap_start = max(period_start, o.effective_from)
        overlap_end = min(period_end, span_end)
        if overlap_end < overlap_start:
            continue
        days = Decimal((overlap_end - overlap_start).days + 1)
        temp_fac = replace(
            facility,
            operational_control=o.operational_control,
            financial_control=o.financial_control,
            equity_share_pct=o.equity_share_pct,
        )
        weighted_days += days * inclusion_share(temp_fac, boundary_method)

    return min(Decimal(1), (weighted_days / Decimal(total_days)).quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP))


def evaluate_base_year_recalculation(
    base_year_tco2e: Decimal,
    structural_change_delta_tco2e: Decimal,
    reason: str,
    significance_threshold_pct: Decimal = Decimal("5.0"),
) -> Dict[str, object]:
    """
    GHG Protocol Corporate Standard Chapter 5 structural change significance test.
    """
    base = Decimal(base_year_tco2e)
    delta = Decimal(structural_change_delta_tco2e)
    threshold = Decimal(significance_threshold_pct)
    if base <= 0:
        pct_change = Decimal(100) if delta != 0 else Decimal(0)
    else:
        pct_change = (abs(delta) / base * Decimal(100)).quantize(PCT_PRECISION, rounding=ROUND_HALF_UP)

    triggered = pct_change >= threshold
    adjusted_base = (base + delta).quantize(TONNE_PRECISION, rounding=ROUND_HALF_UP) if triggered else base
    return {
        "standard": "GHG Protocol Corporate Standard Ch. 5 Base Year Recalculation",
        "original_base_year_tco2e": base,
        "structural_change_delta_tco2e": delta,
        "pct_change": pct_change,
        "significance_threshold_pct": threshold,
        "recalculation_required": triggered,
        "status": "BASE_YEAR_SIGNIFICANT_STRUCTURAL_CHANGE" if triggered else "BELOW_SIGNIFICANCE_THRESHOLD",
        "recalculated_base_year_tco2e": adjusted_base,
        "reason": reason,
    }


@dataclass(frozen=True)
class Scope3Activity:
    id: str
    category: str
    method: str
    quantity: Decimal
    unit: str
    factor_kgco2e_per_unit: Optional[Decimal]
    factor_source: str
    facility_id: Optional[str] = None
    uncertainty_pct: Optional[Decimal] = None


def calculate_scope3(records: List[Scope3Activity]) -> Dict[str, object]:
    """
    Deterministic Scope 3 Value Chain calculation engine (all 15 GHG Protocol categories).
    Requires an explicit cited factor per record (no unverified EEIO or generic defaults injected).
    Propagates IPCC 2006 Approach 1 category & total uncertainty.
    """
    by_category: Dict[str, Decimal] = {cat: Decimal(0) for cat in SCOPE3_CATEGORIES}
    by_method: Dict[str, Decimal] = {m: Decimal(0) for m in SCOPE3_METHODS}
    uncertainty_terms: List[Tuple[Decimal, Optional[Decimal]]] = []
    exceptions: List[dict] = []
    total_kg = Decimal(0)

    for r in sorted(records, key=lambda x: (x.category, x.id)):
        if r.category not in SCOPE3_CATEGORIES:
            exceptions.append({"code": "UNKNOWN_SCOPE3_CATEGORY", "record_id": r.id, "blocking": True,
                               "detail": f"Unknown Scope 3 category '{r.category}'"})
            continue
        if r.method not in SCOPE3_METHODS:
            exceptions.append({"code": "UNKNOWN_SCOPE3_METHOD", "record_id": r.id, "blocking": True,
                               "detail": f"Unknown Scope 3 method '{r.method}'"})
            continue
        if r.factor_kgco2e_per_unit is None or not (r.factor_source or "").strip():
            exceptions.append({"code": "MISSING_SCOPE3_FACTOR", "record_id": r.id, "blocking": True,
                               "detail": "Scope 3 activity requires an explicit factor and source citation"})
            continue
        kg = (Decimal(r.quantity) * Decimal(r.factor_kgco2e_per_unit)).quantize(KG_PRECISION, rounding=ROUND_HALF_UP)
        by_category[r.category] += kg
        by_method[r.method] += kg
        total_kg += kg
        u = Decimal(r.uncertainty_pct) if r.uncertainty_pct is not None else DEFAULT_SCOPE3_UNCERTAINTY_PCT[r.method]
        uncertainty_terms.append((kg, u))

    combined_u = _pct(combine_sum(uncertainty_terms)) if uncertainty_terms else None
    total_t = to_tonnes(total_kg)
    supplier_pct = _pct((by_method["supplier_specific"] / total_kg * Decimal(100))) if total_kg else Decimal("0.00")

    return {
        "total_kg": total_kg,
        "total_tco2e": total_t,
        "by_category_kg": {k: v for k, v in by_category.items() if v > 0},
        "by_category_tco2e": {k: to_tonnes(v) for k, v in by_category.items() if v > 0},
        "by_method_kg": {k: v for k, v in by_method.items() if v > 0},
        "supplier_specific_share_pct": supplier_pct,
        "uncertainty_pct": combined_u,
        "blocking": any(e["blocking"] for e in exceptions),
        "exceptions": exceptions,
    }


def combine_scope123_uncertainty(
    scope1_kg: Decimal,
    scope1_u: Optional[Decimal],
    scope2_loc_kg: Decimal,
    scope2_loc_u: Optional[Decimal],
    scope3_kg: Decimal,
    scope3_u: Optional[Decimal],
) -> Dict[str, object]:
    """IPCC 2006 Approach 1 Eq. 3.2 quadrature propagation across Scope 1, Scope 2 location, and Scope 3."""
    terms = []
    if scope1_kg > 0 and scope1_u is not None:
        terms.append((Decimal(scope1_kg), Decimal(scope1_u)))
    if scope2_loc_kg > 0 and scope2_loc_u is not None:
        terms.append((Decimal(scope2_loc_kg), Decimal(scope2_loc_u)))
    if scope3_kg > 0 and scope3_u is not None:
        terms.append((Decimal(scope3_kg), Decimal(scope3_u)))
    combined = _pct(combine_sum(terms)) if terms else None
    return {
        "approach": "IPCC 2006 Vol. 1 Ch. 3 Approach 1 Quadrature (Scope 1 + 2 Location + 3)",
        "combined_uncertainty_pct": combined,
        "scopes_included": [
            s for s, kg, u in (
                ("scope1", scope1_kg, scope1_u),
                ("scope2_location", scope2_loc_kg, scope2_loc_u),
                ("scope3", scope3_kg, scope3_u),
            ) if kg > 0 and u is not None
        ],
    }
