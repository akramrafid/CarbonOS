# 12. Energy from readings

Method: [04](04_MEASUREMENT_METHODS.md). Code: `inference/esg_rag/meter_energy.py`, version `meter-energy-1`. Exact decimal numbers, no rounding before the last step.

| Figure | How | On the page |
|---|---|---|
| Amount in a period | Counter: last minus first. Power: area under the readings | Yes, with "covers … % of the period" |
| Mean power | Amount divided by the **measured** time | Curve |
| Highest load | Highest mean of 15 minutes, on the quarter-hours of the clock | Yes, with how many quarters were not measured |
| Rest | Main meter minus the meters behind it | Yes, only with at least 99 % covered |
| Use outside working hours, beyond a limit | Hours that a person entered | Findings |
| Hour by day of the week | Mean of the measured hours | Map of hours |
| Two factories, energy for each piece, use of equipment, power factor | **Not on the page.** Power factor from sums is calculated and tested, but no meter for reactive energy exists here. Pieces need production figures from a person | |

**What a counter knows across a gap.** Readings at 9:00 and 14:00 give the exact amount between them, but not how it was spread. So the total is complete, and the five hours stay hatched in the curve with "not measured".

## Is it right?

| Check | Result |
|---|---|
| Examples calculated by hand in [04](04_MEASUREMENT_METHODS.md) | Equal to the last digit |
| 1,000 random series with gaps, resets and irregular times against a second program (`tests/validation/meter_reference.py`) that works with fractions and the other way round: it cuts the time at every reading and asks what is known about each piece | Largest difference below 0.000001 kWh, the same stretches unknown |
| Invented factory: 18 days, each day and hour, every counter | Equal to what the factory "used", to the last digit |
| Change of the clocks, days of 23 and 25 hours | Tested |
| Errors planted in the code | All noticed ([19](19_FAULTS_AND_VERIFICATION.md)) |
| Real meters | **NOT EVALUATED** |

The second program was written by the same author. This is **internal verification**.
