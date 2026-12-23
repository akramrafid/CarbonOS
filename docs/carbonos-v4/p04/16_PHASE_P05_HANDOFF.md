# 16. Hand-over to P05

**P05 has not been started.**

## What P05 can build on

| Need | Use |
|---|---|
| A document with status, version and two people | `evidence_service.py`. Change a status only through `_move()` |
| Values from a bill | `GET /api/esg/evidence-documents/{id}` with place, confidence and finding for each value |
| A new bill layout | A profile as data, approved by two people. No code |
| A new official source | An entry in `corpus/registry.json`, checked by `corpus_governance` |
| A new answer from the ledger | One read-only tool in `ALLOWED_COPILOT_TOOLS`, with codes instead of sentences |
| A language model | One place, `generation_mode`; its text has to pass the same checks as now |

## Rules to keep

1. The rules of the [P03 hand-over](../p03/16_PHASE_P04_HANDOFF.md) stay in force.
2. No tool of the Copilot writes. Its list is fixed in code.
3. A reading is a proposal. Two people stand between it and the ledger.
4. If something is not found, say so. Never fill in a usual value.
5. Two readings that agree are still no proof. A number from a scan is quoted only as a person left it.
6. Test on a fresh installation and in the service image. The development laptop has packages that others lack.
7. A question set is frozen with its hash before it is run, and run once. **All three sets of P04 are used up.** A new claim needs a new set, best written by somebody else.
8. After a change of a pinned PDF: `cd inference && python -m esg_rag.table_cells`.
9. Refusals carry a code; the page words it in both languages.
10. A new address with a record number goes into `test_esg_cross_tenant_sweep`.

## Ready for P05 when

| # | Criterion | State | Who |
|---|---|---|---|
| 1 | P04 pull request green on its last commit | See [14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md) | |
| 2 | The owner has decided on the verdict of P04 | Open | Owner |
| 3 | Exposed keys of P01 replaced | Open | Account holders |
| 4 | Decision: may work continue while P01 is blocked? | Open | Owner |

These are not needed to start, but without them P05 inherits the limits of P04:

| # | Input | Who |
|---|---|---|
| 5 | 200 consented bills from five issuers, two labellers ([04](04_OCR_DATASET_AND_EVALUATION.md)) | Owner, pilot factories |
| 6 | A person who writes and judges Copilot questions independently | Owner |
| 7 | Decisions on sources ([05](05_CORPUS_GOVERNANCE_AND_LICENSING.md)), the grid factor letter first | Owner, carbon accountant |
| 8 | ClamAV on a real server | Whoever runs the server |
| 9 | Decision on an outside language model | Owner |

## Work left on purpose

| Item | Why |
|---|---|
| Bangla digits without a person | Tesseract is not good enough. Other readers need real bills for a fair comparison |
| Values from renewable records, meter lists and supplier declarations | No sample to define the fields |
| Calibrated confidence | Needs real bills |
| The six known Copilot faults in [09](09_ABSTENTION_AND_GROUNDING_EVALUATION.md) | Repairing them would use up the last question set |
| Index of NDC 3.0 and ECR 2023 | Rights and a check by a person come first |
