# 06. Finding unusual records

**A flag is a question about one month. It proves neither an error nor fraud.** How well the rules find real faults in real factories is **NOT EVALUATED**: there are no labelled cases.

Code: [climate_anomalies.py](../../../inference/esg_rag/climate_anomalies.py) (statistics), [climate_alerts.py](../../../inference/esg_rag/climate_alerts.py) (records).

## The eleven rules

| Kind | Rule | Flag when |
|---|---|---|
| Data quality | Month missing | No complete record between or after recorded months. Low importance while a record waits for approval |
| Data quality | Wrong size | More than 5 times larger or smaller than usual: a decimal point, or MWh written as kWh |
| Data quality | Unit changed | The unit on the record differs from the month before |
| Data quality | Same figure again | Equal to the month before, to the last digit |
| Reporting | Possible duplicate | Same days and same amount on two meters |
| Reporting | No evidence | Records without a document or reference that make up at least 5 % of that energy |
| Reporting | Emissions per unit changed | More than 10 % from one month to the next in the ledger's own figures |
| Operation | More than the machine can do | A generator's output above rated power × hours |
| Operation | New level | Three unusual months in a row on the same side |
| Statistics | Unexpectedly high or low (two rules) | See below |

**Unexpected** means: the difference from the forecast of that month, made from the months before it, is larger than three times the usual spread **and** at least 20 %. The spread is the median absolute deviation, which a single odd month cannot inflate. The first month judged is the 18th. A flagged month is replaced by its expected value when later months are judged, so one wrong bill does not hide the next.

## What the brief asked for and where it is

| Condition | Where |
|---|---|
| Higher electricity, fuel spikes, falling gas | Unexpectedly high or low |
| Gaps | Month missing |
| Duplicate meters or invoices | Possible duplicate. A second record for the same meter and days is refused by the ledger already |
| Units | Unit changed; Wrong size |
| **Negative or impossible values** | **Negative values are refused** by the entry form, the database and the calculation, before any rule (`test_esg_p02_accounting_contract`). An output above the machine's limit is flagged |
| **Change from month to month** | **Measured and not built**, below |
| Deviation from the season, change of level | Unexpectedly high or low; New level |
| Activity against emissions | Emissions per unit changed |
| Missing evidence | No evidence |

### Why there is no month-to-month rule

[month-over-month.json](evidence/month-over-month.json), unchanged public data:

| Change from the month before | Customers with at least one such month | Flags per customer and year |
|---|---|---|
| Above 20 % | 63 % | 0.80 |
| Above 50 % | 13 % | 0.11 |
| *The rules of the product, same customers* | *19 %* | *0.19* |

At 20 % such a rule would raise four times as many flags, mostly because of the season. At 50 % it would miss most of what matters. Comparing with the expected month does the job better.

## Test with planted faults

One fault was planted in the data of each of 150 customers who had no part in choosing the limits. [One run](evidence/anomaly-confirmation.json).

| Planted fault | Found |
|---|---|
| Ten times too large | 100 % |
| Divided by 1,000 | 100 % |
| Copied from the month before | 100 % |
| Zero instead of a value | 95.9 % |
| Half | 93.2 % |
| One and a half times | 87.2 % |
| Lasting rise by 30 % | 78.8 % |
| Three quarters | 71.4 % |
| One and a quarter times | 63.9 % |

The median delay is 0 months: a found fault is usually found in the month in which it happens. A lasting change needs up to three months to be called a new level.

**These figures show that the rules work as written.** They say nothing about how often such faults happen or how real ones look.

## False alarms

The data have no labels, so every flag on unchanged data counts as an upper limit for false alarms; some may be real events.

| 150 customers, 298 customer-years | |
|---|---|
| Statistical flags per customer and year | **0.165**: one in six years for each kind of energy |
| Customers without any | 84.7 % |
| Unexpectedly high / low / new level | 24 / 9 / 16 |
| "Wrong size", counted separately | 26 |

"Wrong size" is common in these data because some customers stop and start. In a factory that closes for months it would also appear.

| Condition fixed beforehand | Result |
|---|---|
| At most 0.75 flags per customer and year | 0.165. **Met** |
| At least 95 % of wrong decimals and units found | 100 %. **Met** |
| At least 70 % of the large rises and drops found | 87 and 93 %. **Met** |

## How the limits were chosen

Nine pairs on the selection half: [anomaly-selection.json](evidence/anomaly-selection.json).

| Spreads | Share | Flags per year | ×1.5 found | ×0.5 found | ×1.25 found |
|---|---|---|---|---|---|
| 3 | 15 % | 0.311 | 91.1 % | 92.3 % | 66.9 % |
| **3** | **20 %** | **0.189** | **91.1 %** | **92.3 %** | **59.8 %** |
| 3 | 30 % | 0.116 | 88.7 % | 91.7 % | 18.2 % |
| 4 | 15 % | 0.161 | 87.1 % | 87.6 % | 50.0 % |
| 4 | 20 % | 0.122 | 87.1 % | 87.6 % | 47.6 % |
| 4 | 30 % | 0.091 | 84.0 % | 87.0 % | 16.4 % |
| 5 | 15 / 20 / 30 % | 0.107 / 0.091 / 0.067 | 78–79 % | 83–84 % | 13–36 % |

The other limits (5 times, 5 %, 10 %, three months) are settled by judgement and **were not tuned on data**. Neither were the rules on single records tested on outside data: they need meters, units and documents, which the public data do not have.

## Stability

Later months do not change an earlier flag, except that three in a row become one flag "new level". A second check of the same records adds nothing. Both are tested.

## Known weak points

- An odd month shortly **before** the 18th is not flagged itself, because there is too little to compare with. It can make the months after it look unusual. In a probe, a spike of 90 % in month 17 led to a flag "new level" in month 18. This was found while writing this report. The rules are frozen by hash and were not changed for it.
- Before the 18th month only the simple rules work: missing, wrong size, repeated, unit, duplicate, evidence, machine limit.
- After a real change of level, the first two months appear as single flags.

## Learned detectors

None was tried. The written rules met the conditions, and every one of them can be read aloud. The brief allows a learned model only after it beats such rules, and for that labelled cases are needed.

## Precision and recall on real cases

**NOT EVALUATED.** The product counts how many flags people dismissed. It states a share only from 20 decided flags on.
