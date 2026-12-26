# 06. Baseline, additionality, monitoring

## Three rules in every step

1. What nobody stated is a gap. It is never "yes", and a missing number is never zero.
2. A statement without evidence stays a statement.
3. The best result is "ready for an outside review".

## Applying a method

| Answer | When |
|---|---|
| `NOT_EVALUATED` | No method chosen, or nothing stated |
| `INSUFFICIENT_EVIDENCE` | At least one condition was not stated |
| `POTENTIALLY_APPLICABLE` | All stated, but evidence is missing |
| `REQUIRES_SPECIALIST_REVIEW` | The text was not read here, or a condition needs judgement |
| `NOT_APPLICABLE` | Another kind of project, a condition is not met, or the method is not in force |
| `APPLICABLE` | Every checked condition has accepted evidence |

The safeguards of P08 stay: for VM0047 a satellite index alone is not enough, and for VM0033 soil and water must be measured.

## Baseline

Four parts: history, what would happen without the project, laws and rules, alternatives. Each needs text **and** accepted evidence. With all four the state is "needs a specialist". The program calculates no baseline.

## Additionality

The steps are those of the chosen method, or of A6.4-STAN-METH-003. For each step a person says whether it supports the project and links evidence.

| Situation | Result |
|---|---|
| Form filled in, no evidence | `EVIDENCE_GAPS`. It does not pass |
| One step speaks against | `CONTRADICTED` |
| Evidence for each step, no specialist | `REQUIRES_SPECIALIST_REVIEW` |
| Evidence and a specialist's opinion for each step | `READY_FOR_OUTSIDE_REVIEW` |

- Where a method sets a rate for common practice, the rate itself must be given. "Yes" is no answer.
- A difference between satellite images is not a step. It can be linked as evidence and proves nothing alone.
- `decided_by` is always `OUTSIDE_BODY`.

## Evidence

Evidence is **never typed**. It is a pointer to a record of another section, with the fingerprint of that day.

| Source | Counts when |
|---|---|
| Locked annual report (P02) | Locked |
| Activity, bill (P03, P04) | Approved or posted; not estimated |
| Document | Accepted by a second person |
| Satellite result, field record (P08) | Accepted there |
| Meter readings (P09) | Real device, complete days, calibrated |
| Calibration | Real, certificate accepted |
| Compliance record (P07) | Reviewed there |
| Forecast (P05), plan (P06) | **Never**: neither is a measurement |
| Anything in an example workspace | **Never** |

It must also be accepted in the project by a second person, and the source must still say the same. When the source changes, the evidence stops counting and the page says so.

## Monitoring periods and reports

- Periods never share a day and never begin before the project.
- A gap between periods stops a project whose carbon can be lost again. For others it is a warning.
- A report takes its figures from accepted evidence only. **Nobody can type a figure.**
- "Follow the figures" leads from each figure to its source of today, and shows whether report, evidence and source still agree.

```mermaid
flowchart LR
    S[Record in another section] -->|fingerprint| E[Evidence] -->|second person accepts| C{Fit, accepted,<br/>unchanged?}
    C -->|yes| R[Figure in a report]
    C -->|no| X[Shown with the reason, does not count]
    R -->|follow| S
```

## Not built, and why

| Left out | Reason |
|---|---|
| Quantity of reductions or removals | No method in force has its inputs here: no field plots, no measured methane, no approved baseline |
| Uncertainty deduction | It belongs to a quantity |
| Leakage figure | VMD0054 was not read, and its inputs do not exist |
