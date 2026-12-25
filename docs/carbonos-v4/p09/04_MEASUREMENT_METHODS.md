# 04. Methods for readings, energy and flags

**The method, written before the software.** What was built: [11](11_QUALITY_AND_CALIBRATION.md), [12](12_ENERGY_ANALYTICS.md), [13](13_ACCOUNTING_INTEGRATION.md). No reading of a real device exists. The examples were calculated by hand and by a small program.

## Quality of a reading

The original is never changed. Each reading gets a state and a list of reasons.

| State | Meaning | Used for energy |
|---|---|---|
| Valid | Passed all rules, calibration is valid | Yes |
| Not calibrated | Passed the rules, no valid certificate | Yes, marked. **Not for a ledger draft** |
| Suspect | A rule asks for a look | Shown apart |
| Invalid | Physically impossible | No |
| Missing | Expected and not there | No, and **never zero** |

"Simulated" is not a state of quality but an origin, and stands beside each of them.

| Finding | Rule | Limit from | State |
|---|---|---|---|
| Missing | No reading within 2.5 times the usual distance | Point | Missing |
| Late | Received long after it was measured | 30 days | Kept, marked |
| Impossible | Outside the physical limits; more energy than the highest power allows | Nameplate, kind | Invalid |
| Stuck | A momentary value does not change at all while the plant runs | Point; needs the state of the machine | Suspect |
| Jump | Change faster than possible | Point | Suspect |
| Clock | Median of receipt minus device time drifts away | 2 minutes | Suspect |
| Unit | Not permitted for the point | Kind | Refused |
| Calibration expired | Date | Certificate | Not calibrated |
| Counter falls | Below | Below | Below |
| Slow drift | **Only with a second meter, a bill or a calibration.** One sensor alone cannot show whether it drifts or the world changed | Comparison | Suspect |

A constant voltage or a machine that is off is no fault. So "stuck" needs to know whether the plant runs; without this the answer is "cannot be judged".

**Calibration.** Correction only with a certificate that names test points, inside their range, as a separate value with its version. Without one: "accuracy not known". The class printed on a meter is not proof of its accuracy today.

## Energy

| Case | Rule | Example |
|---|---|---|
| Counter | Last minus first | 48,211.3 to 48,236.3 = 25 kWh |
| Counter passes its end | Only if the number of digits is known and the result is possible | 99,990 to 15 with five digits = **25 kWh** |
| Counter was reset | The other reading would be impossible | 45,210 to 3: passing the end would mean 54,793 kWh in 15 minutes. **Unknown for this interval, not zero** |
| Power, irregular times | Area under straight lines between readings | 60, 60, 120, 0 kW at minute 0, 10, 40, 60 = **75 kWh**. The simple mean of the readings would give 60 |
| Gap | No line across it | 30 of 60 minutes missing: energy of the measured half, "50 % measured", **no total** |
| Transformer ratio | Applied once, with its date, shown | |
| Peak | Highest **average** over 15 minutes. The utility's own period has to be entered | 10 minutes at 50 kW and 5 at 200 kW = **100 kW**, not 200 |
| Power factor over time | From sums of kWh and kvarh | 80 kWh with 60 kvarh, then 10 with 38.7: **0.67**. The mean of both factors would say 0.53 |

A counter is preferred to calculated power. If both exist, they are compared.

**Accuracy.** A meter of ±1 % behind a transformer of ±0.5 % gives about ±1.1 %. This error is the same in every reading, so **a year of readings is not more accurate than one**. `uncertainty.py` already treats errors that belong together. Without class and certificate the uncertainty is "unknown".

Figures derived from this (load curve, use of equipment, energy for each piece, comparison of plants) need at least 95 % measured time. Below, the page shows the measured part and no comparison. Energy for each piece needs the production from a person; it is never derived from electricity.

## Comparison with bills

Emissions change **only** through the ledger, by its existing rules and factors.

| Step | Rule |
|---|---|
| 1 | The main meter and the bill must cover the same meter, days and hours. Otherwise: "not comparable" |
| 2 | At least 99 % measured time. Missing time is **not** filled up |
| 3 | Difference within the uncertainty of both: "agrees". Outside: "differs", with both figures. Uncertainty unknown: figures without a judgement |
| 4 | **The bill stays in the ledger.** The meter is a check |
| 5 | Is there no bill, a person can make a draft from a calibrated physical meter. Another person approves |
| 6 | A point behind a meter that is already covered is refused for the same time |

A new origin for activities ("meter") needs a change of the ledger's list and thereby a new version with the tests of P02. No total of P02 to P08 may change.

Reductions, avoided emissions or credits are not calculated from readings.

## Unusual values

First version, simplest rules first; each can be read aloud:

1. Outside a limit that a person set.
2. Faster change than possible.
3. Far from the usual value for this hour and kind of day. Usual: median of the last weeks; spread: median of the deviations. Only the past is used.
4. Use outside working hours that a person entered.
5. Any of these for longer than a set time.

A flag says "look here". It never says "defect". A learning method comes only if it is clearly better on data it has not seen, by the test in [05](05_VERIFICATION_PLAN.md). **Predicting failures is not planned**: there are no recorded failures to test it with.

## Incidents

States, rights and reasons as in [P05, 07](../p05/07_ALERT_LIFECYCLE_AND_EXPLANATIONS.md). New:

| Rule | Purpose |
|---|---|
| One open case for each point and rule; more findings are added to it | No flood |
| Rest period after closing | No repetition |
| A silent gateway makes one case, not one for each sensor | No flood |
| Not acknowledged in time: shown higher up | Escalation inside the page |
| "Abnormal reading" and "defect confirmed by (person)" are different fields | Honest words |
