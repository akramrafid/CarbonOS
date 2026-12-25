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
