# 04. Flags for unusual use: second attempt

## Protocol, written before any new run

The rule `meter-flags-2` missed its limits in seven of nine cases ([P09, 07](../p09/07_FLAG_TEST_PROTOCOL.md)). This is the plan for a better one. **The limits are the old ones:** at most 1 false flag for each meter and week, and at least 90 % of the planted faults of 50 % for 4 hours found, for "too high" and "too low" each, with all readings, with 5 % and with 20 % of the readings missing.

### Data

| Part | Content | Used for |
|---|---|---|
| **Development** | All connections of the Portuguese set and the steel works. They were judged once and are spent | Finding causes, choosing |
| **Development** | 20 German plants of 2016 from "Load profile data of 50 industrial plants in Germany for one year", KIT, [doi 10.5281/zenodo.3899018](https://doi.org/10.5281/zenodo.3899018), CC BY 4.0 | Finding causes, choosing |
| **Development** | Machines at odd places of the alphabetical list in "High-resolution Industrial Production Energy (HIPE)", KIT, [doi 10.5281/zenodo.14054902](https://doi.org/10.5281/zenodo.14054902), CC BY 4.0 | The same for single machines |
| **Final 1, sealed** | The 30 German plants of 2017. According to the publisher none of them is among the 20 of 2016 | Judged **once** |
| **Final 2, sealed** | Machines at even places of the list in HIPE, and the main meter | Judged **once** |

Final 1 differs from the development data in plants **and** in year, so the split is by equipment and by time. Its file was downloaded, its checksum compared with the publisher's, and its right to be read was taken away until the judging run. Nothing of these data is copied into this repository.

### Rules of the test

1. Same faults, same number of places for each fault, same rule for taking part (at least 1 kW on average, no more than 1 % zeros) as before. Meters that do not take part are counted and named.
2. A rule sees only the past. For both final sets the first eight weeks are past only.
3. Every flag on unchanged data counts as false.
4. A missing reading is one missing quarter of an hour, taken out at random.
5. A rule may say "I cannot judge this meter". **Its faults then count as not found.** The figures for the judged meters alone are shown beside it and decide nothing.
6. Days off: Saturday, Sunday and the holidays of the whole of Germany for the German plants, as a person would enter them.
7. Every method that was tried is listed, also the bad ones.
8. The rule that is judged is fixed by a commit before the final data are opened. After that nothing is changed. The requirement is met only if **all six** final cases are within the limits. Otherwise the rule stays experimental and switched off.

---

*Everything below was written after the runs.*

## Result: the requirement is **not met**

Rule `meter-flags-3`, fixed by commit `6019ed5` before the final data were opened. Each final set was judged once.

| Final data | Missing readings | False flags per meter and week (limit 1) | 50 % too high found (limit 90 %) | 50 % too low found (limit 90 %) | Share of the time the rule judged | Within the limits |
|---|---|---|---|---|---|---|
| 27 plants of 2017 | none | 0.06 | **6.2 %** | **4.3 %** | 4.5 % | no |
| 27 plants of 2017 | 5 % | 0.06 | **3.1 %** | **4.9 %** | 4.8 % | no |
| 27 plants of 2017 | 20 % | 0.03 | **1.2 %** | **1.9 %** | 2.4 % | no |
| Main meter of the machine data | none, 5 %, 20 % | 0 | **0 %** | **0 %** | 0 % | no, three times |

**0 of 6 cases are within the limits.** The rule stays experimental and switched off, opens no incident, and is not tuned any further.

- Three plants did not take part (LG 12, 14, 17: too little use or too many zeros).
- Of the sealed machines only the main meter took part. The five others stand still too often: ChipSaw, PickAndPlaceUnit, SolderingOven, VacuumPump1, WashingMachine. The same holds for all five development machines, which stand still for 81 to 96 % of the time. **For single machines this kind of rule gives no answer at all.**
- Numbers: [plants](evidence/flags3-final-plants-2017.json), [machines](evidence/flags3-final-machines-even.json), [development machines](evidence/flags3-development-machines-odd.json).

### What the new rule does better, and what that is worth

Version 3 tests itself on the past of each meter and says "I cannot judge this meter" when it would miss too much. On the 2017 plants it was silent for 95 % of the time. In the small rest it found 10 of 10 raised and 7 of 8 lowered faults on complete data, usually three hours after the start. That is too few to claim anything. A silent rule is honest, and it is no detector. By the protocol a fault it does not judge counts as not found.

## Why version 2 failed

| Question of the brief | Finding on the development data |
|---|---|
| **Missing observations** | The cause of the four misses in Portugal. The three misses of the steel works have another one, see "Dataset characteristics". Version 2 threw away every hour in which one quarter was missing; with 20 % missing only 41 % of the hours remain. With the best threshold known afterwards, whole hours give about 50 % found in Portugal, hours measured at least half give 97 % and 99 %. Version 3 uses the second way |
| **Dataset characteristics** | The Portuguese connections are mostly buildings and networks with a steady rhythm. Factories are not like that: many change by 50 % within hours in normal operation. A planted change of 50 % then looks like an ordinary day |
| **Sampling** | All sets give 15-minute values, judged as hours. One hour alone is too noisy: 32 % found in Portugal and 48 % in plants; four hours together 97 % and 56 % |
| **Season and weekday** | The same hour of the last week or of yesterday finds almost as much as the median of six weeks (Portugal, complete: 90 % and 87 % against 89 %). Following the level of the last three days adds eight points |
| **Operating state** | A comparison with "days that began like today" helps in Portugal (94 %) and not in plants. The load alone does not say what the factory was making |
| **Class imbalance** | Real faults are not marked in any set, and they are rare. Therefore every flag counts as false, and the share found comes from planted faults only |
| **Threshold** | One common threshold serves nobody: at 1 false flag a week on average the plants reach 24 % and 4 %. With an own threshold for each meter, chosen with hindsight, 50 % and 43 % |
| **Delay** | Two to three hours for found faults; a slow drift of 1 % a day after 106 hours or later |
| **Distribution shift** | Rules chosen on Portugal do not carry over to plants, and those of 2016 do not carry over to 2017: the rule judged 14 % of the time on the first and 4.5 % on the second |

## Every method that was tried

Found "too high" / "too low" in percent, at no more than one false flag a week. The threshold was chosen **for each meter with hindsight**, which flatters every method. A real rule can only be worse. Program and raw output: [evidence/lab](evidence/lab/).

| Method | 17 German plants, complete | 24 connections in Portugal, 20 % missing | Steel works, complete |
|---|---|---|---|
| Median absolute deviation, one hour | 47.5 / 38.2 | 32.3 / 32.3 | 8.3 / 0 |
| Hampel filter, 24 hours | 22.5 / 13.7 | 26.4 / 20.1 | 0 / 0 |
| EWMA of the seasonal residual (0.4) | 54.4 / 46.1 | 95.1 / 96.9 | 25.0 / 0 |
| CUSUM of the seasonal residual (0.3) | 54.4 / 43.1 | 95.1 / 96.9 | 25.0 / 0 |
| CUSUM (0.5) | 43.1 / 31.4 | 61.5 / 64.9 | 25.0 / 0 |
| Seasonal residual, three hours in a row | 47.1 / 46.1 | 94.4 / 98.6 | 8.3 / 0 |
| Seasonal residual, mean of three, share | 50.5 / 43.6 | 95.1 / 95.1 | 8.3 / 0 |
| … mean of three, spread | 52.5 / 47.1 | 92.0 / 92.4 | 25.0 / 0 |
| … mean of four, spread | 56.4 / 51.0 | 92.7 / 93.4 | 25.0 / 0 |
| … mean of three, share and spread | 54.9 / 46.6 | 96.5 / 96.9 | 33.3 / 0 |
| … mean of four, share and spread | 56.4 / 51.5 | 96.5 / 98.6 | 25.0 / 0 |
| Learned expectation (boosted trees), mean of three, share | 47.5 / 45.1 | 97.6 / 99.0 | 8.3 / 0 |
| Learned expectation, mean of three, share and spread | 54.4 / 49.5 | 98.3 / 98.3 | 8.3 / 0 |
| **Learned expectation, mean of four, share and spread** | **56.4 / 52.9** | **98.3 / 99.3** | 16.7 / 0 |
| Change point, 4 against 12 hours | 16.2 / 11.3 | 16.0 / 22.9 | 0 / 0 |
| Isolation Forest on the residuals | 43.6 / 39.2 | 92.0 / 94.4 | 0 / 0 |

The first round compared eleven ways to say what is usual, on 80 Portuguese connections with complete data and a hindsight threshold for each: median profile 89.3 / 98.0; profile with the level of 72 hours 97.4 / 99.4; with the level of 12 hours 91.6 / 97.7; last four hours 31.9 / 0; EWMA of the level 25.7 / 0; yesterday 86.7 / 95.8; last week 89.9 / 98.2; days like today 93.9 / 98.1; the same scaled 94.0 / 98.5; with a window of 24 hours 96.4 / 99.4; the median of five of them 97.3 / 99.6.

**Even the best of them, with hindsight, finds about half of the faults in factories.** The learned model is not better than the simple rule by a margin that would justify a model nobody can explain. Version 3 therefore uses the simple one: the median of the same hour, the level of the last 72 hours, four hours together, and the measured half of an incomplete hour.

On the development data version 3 judged the 2016 plants for 14 % of the time with 0.09 false flags a week and found 86 to 100 % where it judged, 12 to 19 % by the strict count. In Portugal (every 16th connection) it judged 91 % of the time with 0.70 false flags a week and found 82 to 90 % by the strict count. Allowed false flags in its own past of 0.7, 1.0 and 1.4 a week were tried; 1.0 was kept.

## What could help

No threshold fixes this. The load curve of one meter does not contain the reason for a change. A better answer needs other information, which no public set offers and which a pilot factory could give:

1. the production plan or the state of the machine (running, set-up, off);
2. several meters of the same line together;
3. recorded real faults, so that "found" means something.

Until then the platform offers rules with limits that a person enters: a limit, use after hours, a silent device, an impossible or stuck reading. They are exact, and only they open incidents.
