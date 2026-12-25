# 04. Base year and ownership

Code: [`base_year.py`](../../../inference/esg_rag/base_year.py) calculates, [`base_year_service.py`](../../../inference/esg_rag/base_year_service.py) handles people and records. Basis: GHG Protocol Corporate Standard, chapters 3 and 5.

## How it works

1. One administrator proposes a policy: base period, threshold, and how changes are added up. Another approves it. It becomes a numbered version and is never edited.
2. Each change is recorded with a date, a reason and evidence. For a purchase, sale or change of control, the shares come from the **dated ownership entries**, not from the person who types.
3. A second person approves the change.
4. All approved changes are tested **together**:

       change = base-year emissions of the operation x (share after - share before)
       gross  = sum of the sizes            net = size of the sum

5. At or above the threshold, the status is `RECALCULATION_REQUIRED`. A restatement is requested by one person and approved by another. It creates the next version.

Earlier versions and locked reports stay as they are.

## Kinds of change

Purchase, sale, merger, change of operational control, change of financial control, change of equity share, outsourcing, insourcing, change of method, correction of data.

## Gross or net

Buying 60 t and selling 60 t gives a net change of zero, but the company has changed twice. **Gross is the default** (12 % in this case), and net (0 %) is always shown beside it. The Standard leaves this choice to the company, so it is part of the approved policy.

## Results

| Case | Source | Expected | Result |
|---|---|---|---|
| Company Gamma buys facility C, 15 t | Corporate Standard, Figure 6 | 65 t | 65 t |
| Company Beta sells unit C, 25 t | Corporate Standard, Figure 7 | 50 t | 50 t |
| Four changes of 4 %, threshold 10 % | Rule of chapter 5 on cumulative change | 16 %, recalculate | 16 %, recalculate |
| Buying and selling 60 t each | Hand calculation | gross 12 %, net 0 % | the same |
| Equity 40 → 55 → 70 % of a 200 t site | Hand calculation | 1,060 t | 1,060 t |
| Holland Industries, five operations, three approaches | Corporate Standard, chapter 3, Table 2 | 4,000 / 3,833 / 3,200.5 t | the same |

The third case is defect M-01. Before P02 it never triggered.

## Conflicts

| Situation | Result |
|---|---|
| Two ownership entries overlap | Refused, also when entered at the same moment |
| Two entries contradict each other in older data | The calculation blocks and names the day |
| Ownership changes in the middle of a bill | Blocks until the record is split at that date |
| The size of a change is not known | Status `UNKNOWN`, and it is not counted as zero |
| A new change arrives while a restatement waits for approval | The request is outdated and cannot be approved |
| New base-year figures while a change is open | Refused, because they would hide it |
| Ownership or base year changes after a calculation | The calculation is outdated and cannot be locked |

## Limits

- A person enters how large the operation was in the base year. CarbonOS does not estimate it.
- A site without dated ownership entries uses its present state for every date.
- Once a change is applied, the page shows "—" as its effect, because it now belongs to the new version.
