# 07. Test of the flags: data and division, fixed before the first run

Written before any rule was run on these data. The limits are those of [05](05_VERIFICATION_PLAN.md).

## Data

| | Set 1 | Set 2 |
|---|---|---|
| Name | ElectricityLoadDiagrams20112014, A. Trindade, 2015, [doi 10.24432/C58C86](https://doi.org/10.24432/C58C86) | Steel Industry Energy Consumption, V E, Shin, Cho, 2021, [doi 10.24432/C52G8C](https://doi.org/10.24432/C52G8C) |
| Licence, as stated by the publisher | CC BY 4.0 | CC BY 4.0 |
| Content | 370 real connections in Portugal, kW for each 15 minutes, 2011 to 2014 | One real steel works in South Korea, kWh |
| Known traps, stated by the publisher | Zeros before a client existed; one hour of zeros in March and one doubled hour in October when the clocks change | No time zone stated |

Neither file is copied into this repository. **None of these connections lies in Bangladesh, and nobody recorded real faults in them.**

## Division

| Part | Used for |
|---|---|
| **A-old**: clients with an even number, 2012 and 2013 | Choosing the rules and their numbers. May be run as often as needed |
| **A-new**: the same clients, 2014 | Judged **once** |
| **B-new**: clients with an odd number, 2014 (with 2013 as their past) | Judged **once**. Never seen before |
| **Steel**: the whole of set 2 | Judged **once**, reported beside the others |

A client takes part if it has at least 1 kW on average and no more than 1 % zeros in the years that are used. The hours when the clocks change are left out.

## What is measured

| | |
|---|---|
| False flags | Flags for each meter and week on the **unchanged** data. Nobody knows whether some of them are true, so all of them count as false. This makes the figure worse, never better |
| Found faults | Planted at random times, one in each copy: 4 hours 50 % too high, 4 hours 50 % too low, 8 hours standstill at zero, night use raised by 50 % of the usual day, a slow rise of 1 % a day |
| Delay | From the start of the fault to the end of the hour in which it is flagged |
| Missing readings | The same with 5 % and with 20 % of the readings taken out |

Binding limits: at most **1** false flag for each meter and week, and at least **90 %** of the planted faults of 50 % and more for 4 hours found. If the one run on unseen data misses a limit, the result stays as it is, and the rule is switched off or marked "experimental".

## Stated before the judging run

Added after the rules were chosen on A-old and **before** any run on A-new, B-new or steel.

- The binding limits apply to the complete data **and** to both stages of missing readings. An hour with one missing quarter counts as not measured, so with 20 % missing readings only 41 % of the hours are left. A 4-hour fault then has fewer than two measured hours on average, and a miss is expected there.
- The first rule (8 weeks, 6 spreads, 40 %, three hours) found 42 % and 44 % of the binding faults on A-old and was replaced. Tried on A-old in five sweeps with 41 settings in all, most of them on every third connection.
- Chosen: version `meter-flags-2`; past 6 weeks, at least 4 comparable hours, level of the last 72 measured hours, three hours in a row beyond 1.5 spreads and 30 %, or two beyond 2.5 spreads and 35 %.
- This rule follows a lasting change. A slow drift is not expected to be found. That fault is not binding, and it is reported.

## Result of the one judging run

Rules at commit `984c78f`, run once on 2026-12-25. Numbers: [electricity](evidence/flags-judged-once.json), [steel](evidence/flags-steel-once.json).

| Data | Missing readings | False flags per meter and week (limit 1) | 50 % too high found (limit 90 %) | 50 % too low found (limit 90 %) | Within the limits |
|---|---|---|---|---|---|
| A-new, 164 connections | none | 0.77 | 93.0 % | 94.9 % | yes |
| B-new, 162 connections | none | 0.64 | 92.9 % | 97.3 % | yes |
| A-new | 5 % | 0.68 | 84.8 % | 90.2 % | **no** |
| B-new | 5 % | 0.57 | 84.9 % | 92.5 % | **no** |
| A-new | 20 % | 0.30 | 31.1 % | 35.5 % | **no** |
| B-new | 20 % | 0.26 | 32.4 % | 35.7 % | **no** |
| Steel works, 1 connection | none | **4.28** | 83.3 % of 6 | 83.3 % of 6 | **no** |
| Steel works | 5 % / 20 % | 3.53 / 1.18 | 83.3 % / 66.7 % of 6 | 16.7 % / 0 % of 6 | **no** |

Also seen: one connection in four (A-new) or five (B-new) has more than one false flag a week, the worst about five. A slow drift is found in about one case of three, after eleven days or more. Half of the found faults are found three hours after they begin.

**Consequence.** The limits were missed in seven of nine cases, so the rule "unusual" is **experimental**:

- it is switched off until a person switches it on for a measuring point;
- its flags carry the word "experimental" everywhere;
- the share of hours that could be compared is shown beside it; **Corrected on 25 December 2026 (P09-R01):** this was not true, the service sent it and no page showed it. Since then the page shows how the rule did in its own test on that meter;
- it opens no incident by itself.

The one steel works is the only real industrial plant in the test, and there the rule did worst. Nothing here shows that it works in a factory in Bangladesh. The numbers are not changed after this run. A better rule needs a new version and other unseen data. **Corrected on 25 December 2026 (P09-R01):** a new version was tested on other unseen data and **missed the limits as well** ([P09-R01, 04](../p09-r01/04_ANOMALY_EXPERIMENTS.md)).
