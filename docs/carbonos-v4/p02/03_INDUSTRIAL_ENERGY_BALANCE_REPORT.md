# 03. Energy balance

Code: [`energy.py`](../../../inference/esg_rag/energy.py), version `carbonos-energy-2`.

## The required case

| | MWh |
|---|---|
| Bought from the grid | 100 |
| Generated on site | + 50 |
| Exported | − 10 |
| **Used** | **140** |

CarbonOS reported 100 before. It now reports **140**, with the records behind each term. Tests: `test_one_hundred_plus_fifty_minus_ten` through the API, and case `E01` in the separate calculation.

## The rules

    electricity used = bought + own solar or wind + own generators - exported              (kWh)
    total energy     = fuels + bought electricity, steam and heat
                       + own non-fuel generation - sold electricity and heat                (GJ)

Each term is taken at the organisation's share of the facility. Total energy follows GRI 302-1, on net calorific values.

| Flow | How it is treated |
|---|---|
| Electricity from an own generator | Used electricity, but not added to total energy: its **fuel** is already there. The difference is shown as conversion loss |
| Battery | Charge and discharge are shown and not added. Counting a discharge as supply would count it twice |
| Certificates and contracts | Listed apart. They are claims about generation, not energy, and are never subtracted |
| Steam and heat | In GJ, bought and sold |
| Natural gas | Needs a heating value. Without one the total is unknown |

**An energy balance is not an emissions figure.** Scope 1 and 2 are calculated separately and do not read it.

## Nothing counted twice

| Attempt | Result |
|---|---|
| Electricity recorded as bought on the meter of a solar system, generator or battery | Refused when it is entered (409), and blocked again in the calculation |
| Two records for the same meter and month | Refused, also when two people press the button at the same moment |
| Generator output counted as Scope 2 | Blocked. Its fuel is the Scope 1 line |

## Missing and conflicting data

| Situation | Status | Effect |
|---|---|---|
| Months without a record | `INCOMPLETE` | The missing months are listed. Nothing is filled in |
| A flow with no record at all | "No record" | Shown as such, not as 0 |
| More electricity leaves than enters | `INCONSISTENT` | The report cannot be locked |
| Generator output that does not fit its fuel | Notice or block | Compared with a stated range, for example 0.20 to 0.45 L diesel per kWh |

## Checked against the separate calculation

| Case | Used | Total energy |
|---|---|---|
| `E01` 100 + 50 − 10 | 140,000 kWh | 504 GJ |
| `E02` The 50 MWh come from a generator that burns 14,000 L of diesel | 140,000 kWh | 832.69 GJ |
| `E03` Two sites, one held at 40 %, with battery, steam, and heat bought and sold | 119,000 kWh | 618.4 GJ |

## Limits

- Net calorific values of liquid fuels are IPCC defaults, and their densities are assumptions. The report shows both.
- Losses are shown only where fuel and output are both measured.
- The balance uses monthly or longer records. It is not a real-time meter reading.
