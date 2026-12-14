# 09 — Compliance Hub

Commit `402a375`. For the selected period and framework the hub shows five distinct steps:

| Step | Meaning | Source |
| :--- | :--- | :--- |
| 1. Report prepared | A locked, reproducible snapshot exists | `/api/esg/periods/{id}/snapshots` |
| 2. Evidence available | Per requirement | disclosures + evidence references |
| 3. Internal review completed | Every requirement addressed and the period locked by a second person | dual-control lock |
| 4. Independent verification | **Outside CarbonOS** — always shown as external, never inferred | — |
| 5. Regulatory compliance | **Outside CarbonOS** — always shown as external, never inferred | — |

A generated report can therefore never read as assurance or compliance. `tests/js/complianceModel.test.mjs` keeps
"compliant" and "certified" out of the compliance text, and the Command Center E2E asserts no "compliant" wording.
Disclosure editing, review, publishing, the gap report and CBAM/EUDR preparation are unchanged (server tests:
`test_esg_disclosures.py`).
