# 05 — Climate Intelligence Command Center

Commit `1906953`; data from the ESG API only, each figure with its provenance.

| Panel | Content | Honesty rule |
| :--- | :--- | :--- |
| Period inventory | Scope composition and uncertainty for the selected period | From the latest calculation run; "Internal calculation. Not externally assured or verified." |
| Readiness checklist | Six items (data, evidence, factors, review, lock, disclosures) | No score, no percentage |
| Work queue | Six queues linked to filtered sections | Counts from the server; unknown is shown as unknown |
| Scope 1+2 by period | Per-period totals | Gaps shown; no derived "reduction" |
| Facility contribution | Lines attributed to facilities | Unattributed lines never credited to a facility; facilities without lines are not shown as zero |
| Evidence coverage | Share of lines with an evidence reference | Reference coverage, not verification |

E2E: `tests/e2e/phase03-workspace.spec.ts` — "Command Center shows the inventory with provenance and a readiness
checklist, never a score" asserts the provenance text, six readiness items, six queues, and the absence of "score",
"reduced/reduction" and "compliant".
