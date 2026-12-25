# 11. The demonstration

The walk of P03 is unchanged and needs nothing from P05 ([script](../p03/13_EXECUTIVE_DEMO_EXPERIENCE.md)). P05 adds an **optional extra part** of about three minutes. Leave it out if time is short.

## The extra part

Open "Climate Intelligence" as Contributor.

| # | Step | On screen | Say |
|---|---|---|---|
| 1 | An estimate | Spinning mill: ≈ 279 tCO₂e for July 2026, probably 276 to 281 | "An estimate from 24 approved months, with its range. It is not a report." |
| 2 | Data and method | Drawer: which months, which method, how it did in the past | "Last year's month, corrected by the newest change. Nothing more. Tested on public data from Portugal and the USA, not yet in Bangladesh." |
| 3 | "Why not the whole organisation?" | Refusal: the dyeing unit has 23 of 24 months | "One bill is missing. So there is no figure. It does not guess." |
| 4 | Unusual records, "Check the records now" | Three flags | "Two months without a record, one waiting for approval." |
| 5 | Open the flag of June, electricity | What was found, what was expected, what to do next | "A question to a person. It proves no error and no fraud." |
| 6 | Enter the sample bill, a second person approves, calculate | As in the main walk | "The bill was missing. Now it is there, checked by two people." |
| 7 | Forecast for the whole organisation | ≈ 380 tCO₂e, 377 to 383 | "Now there is one, because the data are complete." |
| 8 | Check again | The flag says "no longer applies" | "A person still closes it. The total changed only through the approved bill." |

If the main walk has already used the sample bill, reset the demo data first.

**Do not say:** artificial intelligence predicts, accurate, detects fraud, live monitoring, sensors, validated for Bangladesh.

**If somebody asks how accurate it is:** "On public electricity data, about 8 % less error than taking last year's month, and more for the next month. For factories here we do not know yet. We need two years of bills from a few factories. That is part of the pilot."

**If somebody asks why the range is so narrow:** "The company is fictional and smoother than a real one. A real range was around 20 % wide in our tests."

## What the brief asked to show

| Point | Step |
|---|---|
| Approved history | 1, the chart |
| Completeness and usable history | 1 and 3 |
| Baseline forecast | Below the chart and in 2: "same month last year" |
| Candidate, if validated | 1: used here, because its past error was lower |
| Ranges | 1 and 7 |
| One understandable anomaly | 5 |
| Its evidence and explanation | 5: no record exists, so there is none to open; the bill in step 6 closes the gap |
| Forecast against report | The sentence below every estimate |

## Nothing is prepared

Every estimate and flag is calculated when the page asks for it, by the same service as for a real organization. There is no stored result, no imitated waiting and no sensor.

The fictional company has exactly 24 months for the spinning mill. So a forecast reaches six months; twelve months are refused with the reason "36 needed".

## Rehearsals

Laptop, every network connection blocked by the system, commit `e2ffb44`; the documents part on `44139e1`, after its repair:

| Part | Language, theme | Result | Time of one run |
|---|---|---|---|
| Climate | English, dark | **3 of 3** | 8.6–8.7 s |
| Climate | Bangla, light | **3 of 3** | 8.7–9.0 s |
| Main walk | English, dark | **2 of 2** | 7.7–7.9 s |
| Main walk | Bangla, light | **2 of 2** | 8.0 s |
| Documents | English, dark; Bangla, light | **3 of 3** each | 11.4–15.1 s |

Records: [evidence/demo](evidence/demo/). The times are those of a script, not of a talk. In CI the climate part runs without a network in Chromium, Firefox and WebKit ([14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md)).

**One failure in CI, repaired.** In the documents part the link "Continue checking this bill" stood below the page picture and moved away while it loaded, so a click missed it. A presenter on a slow computer could have had the same. The link now stands next to "Back to documents" ([14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md)).

A wrong number of flags, a missing range, an estimate where a refusal belongs, a wrong total, an error in the console or a request to an outside address makes a run fail.

**A person has not rehearsed yet.** That condition of P03 stays open.

## Offline start

`scripts/demo/offline.sh` was ready after 1.5 to 1.6 s in three starts, the first of them with an existing database from P04 that was brought to the new schema. A build before that takes about 9 s on this laptop and can be done the day before.

## Before the meeting

1. The day before: `scripts/demo/offline.sh build`.
2. In the room: `scripts/demo/offline.sh`.
3. `node scripts/demo/rehearse.mjs --no-network`, and with `--climate` for the extra part. Both must say PASS.
4. "Reset demo data" before the audience comes.

If the extra part fails, skip it. The recordings cover the main walk only.
