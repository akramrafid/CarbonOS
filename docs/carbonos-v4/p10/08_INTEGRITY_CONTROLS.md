# 08. Counting twice

> The checks compare the records of **one organization**. They are no search in any registry and no legal decision about double counting. The page says this beside the results.

| Code | What it finds | Level |
|---|---|---|
| Serial numbers recorded already | Any shared number, also inside another block | Refused at once |
| Units used already | A second retirement, cancellation or transfer | Refused at once |
| `REGISTRY_REFERENCE_USED_TWICE` | One registry number for two projects | Stops, and refused at once |
| `PERIODS_OVERLAP`, `PERIOD_BEFORE_PROJECT_START`, `PERIOD_ENDS_BEFORE_IT_STARTS` | Days counted twice or wrongly | Stops |
| `PERIODS_LEAVE_A_GAP` | Unmonitored days | Stops where carbon can be lost, else a warning |
| `EVIDENCE_USED_BY_TWO_PROJECTS` | One measurement for two projects | Stops for measured amounts, else a note |
| `METER_AND_BILL_FOR_THE_SAME_TIME`, `EVIDENCE_LISTED_TWICE` | The same electricity twice in one project | Warning |
| `PROJECTS_ON_SAME_LAND`, `PROJECT_OUTLINES_OVERLAP` | Two projects on the same ground | Stops |
| `SAME_KIND_AT_SAME_FACILITY` | Two projects of one kind in one factory | Warning |
| `VINTAGE_OUTSIDE_MONITORED_PERIODS` | Units from a time nobody monitored | Warning |
| `REDUCTION_ALSO_IN_OWN_INVENTORY` | Units given away while the own report counts the same time | Warning |
| `ENERGY_ALSO_CLAIMED_BY_CERTIFICATE` | Solar power also claimed by an energy certificate | Stops |
| `BLOCK_DOES_NOT_ADD_UP` | The parts of a block do not give the whole | Stops |

"Stops" means that the project cannot go to the next stage.

## What the checks cannot see

- A project that somebody recorded elsewhere, in another organization or in a registry.
- Corresponding adjustments between countries under Article 6. That is a decision of governments.
- Two outlines that were drawn wrongly.
- For a person limited to one facility: findings about other facilities. The page says so.

## Failed attempts

| What | Result | Now |
|---|---|---|
| A bare "yes" to common practice passed the step | Found by the second program | The rate itself is needed |
| Old project register compared outlines over **all** organizations and so gave away places | Found in the audit ([01](01_BASELINE_AUDIT.md), A5) | Only the own organization. The old test that expected a refusal across organizations was rewritten, because it held the leak in place |
