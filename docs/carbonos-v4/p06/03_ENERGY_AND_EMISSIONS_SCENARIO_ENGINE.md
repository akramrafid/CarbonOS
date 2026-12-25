# 03. Energy and emissions of a scenario

Model `carbonos-decarb-1.0`. This text is the specification. The second program ([06](06_INDEPENDENT_OPTIMIZER_VERIFICATION.md)) was written from it.

## The rule

A measure never subtracts "its" percentage from the total. **It changes one term of a balance, and the balance is worked out again for every combination and every year.**

Energy use follows production: year *t* = base year × (1 + growth)ᵗ. Existing solar panels do not grow with it.

## Electricity

Use of the site *U* = bought + own solar, from the ledger. The survey splits it into lighting, motors, compressed air, air conditioning and the rest.

| Part | What is left of it |
|---|---|
| Lighting | 1 − saving |
| Motors | [1 − replaced × (1 − old efficiency / new efficiency)] × [1 − driven × drive saving] |
| Compressed air | 1 − leaking × repaired |
| Air conditioning | 1 − saving |
| The sum of all | × (1 − saving by management) |

Then, in this order: the heat pump adds its load; existing panels supply first; new panels supply what is used in the same hour; the grid supplies the rest.

**Solar power by the hour.** Each month has one typical day. Sunshine runs from 6 to 18 h as a half sine. The load follows the pattern of the site:

| Pattern | Share of a day |
|---|---|
| Continuous | Even |
| Two shifts | 90 % between 6 and 22 h |
| Day | 95 % between 8 and 18 h |

Used on site = min(load, sun) in each hour. The surplus is exported up to the connection, if export is allowed; the rest is lost.

> generated = used on site + exported + lost
> use = bought + from old panels + from new panels

A typical day has no clouds and no Friday. It overstates the use on site for a site that rests one day a week. The page says so (`SOLAR_TYPICAL_DAY`).

## Steam and hot water

*F* is the gas of the boiler in GJ (net calorific value, from the ledger).

| Step | Formula |
|---|---|
| Steam | S = F × (1 − stack loss − other loss) |
| Losses in the network | S × (pipes + traps + condensate) |
| Useful heat | S − losses |
| Hot water H | Useful heat × share of hot water |

With measures: each loss is cut by its own measure, stack loss by tuning and economizer (multiplied) or by a new boiler. Hot water is served in this order: heat from waste water, solar heat, heat pump, boiler. Solar heat is limited month by month by the hot water that is left. The heat pump covers its share of H, at most what is left; its electricity is heat / COP.

> new fuel = (useful heat still wanted from the boiler + remaining losses) / (1 − remaining stack loss − remaining other loss)

Gas that is not used in the boiler stays as it is; only energy management acts on it.

## Refrigerants

Leaked kg × warming potential of what is now in the equipment × what the repair leaves.

## Emissions

| | Rule |
|---|---|
| Scope 1 | Gas × kg CO₂e per m³ of the ledger + refrigerants + everything else unchanged |
| Scope 2, location-based | Bought kWh × factor of the ledger × (1 + change of the grid)ᵗ |
| Scope 2, market-based | The same with the market-based factor. **A second view, never added to the first** |
| Exported solar power | Earns money. **It reduces nothing**: it is not in Scope 2 |
| Certificates of the solar power sold | Its use counts as though it came from the grid. No reduction |

The basis (location or market) is chosen for the whole plan. If the ledger has bought green power or no market-based figure, the market view is refused.

The factors come from the calculation of the base year. The Studio has none of its own.

## What is checked in every run

Three balances (electricity, solar power, steam) must close, and nothing may be negative. In the demonstration the largest relative error is 1.2 × 10⁻¹⁶. Above 10⁻⁶, or if a figure is not a number, the engine stops and shows no plan.

## By hand

| Case | Expected | Engine |
|---|---|---|
| A site with 1,000,000 kWh, 10 % lighting, LED saving 50 % | 50,000 kWh less | equal |
| The same use, two measures of 20 % and 10 % | 1 − 0.8 × 0.9 = 28 %, not 30 % | equal |
| Heat pump, COP 4 | 1 GJ of heat moved to 0.25 GJ of electricity; Scope 1 falls, Scope 2 rises | equal |
| Export only | Money, 0 kg | equal |

The full set is `EnergyAndEmissions` in [test_esg_p06_engine.py](../../../tests/test_esg_p06_engine.py).

## Not in the model

Peak load and demand charges, voltage, steam pressure levels, quality of the product, bad weather, single machines, generators on site (unchanged), diesel and vehicles (unchanged), Scope 3, making and scrapping equipment.
