# 19. For the next phase

**P11 was not started.** The roadmap in `docs/carbonos-v4/p00/09_FULL_IMPLEMENTATION_ROADMAP.md` decides what it contains.

## What P11 can use

| Part | Where |
|---|---|
| Projects, records with versions, events | `carbon_tables.py`, `carbon_service.py` |
| Evidence as a pointer with a fingerprint | `carbon_evidence.resolve` and `changed` |
| Reviewer from another organization | `carbon_outside.py` |
| Ranges of units with rules in the database | `carbon_ledger.py`, `carbon_tables.RULES` |
| List of methods with dates | `carbon_rules.json` |

## Rules that must stay

1. No status "issued" and no function that makes a serial number. The test `test_no_place_in_the_program_makes_a_number_or_an_issued_status` must stay green.
2. Simulated and recorded units never meet in one organization.
3. No answer "eligible" or "additional".
4. A figure in a report comes from accepted evidence and is never typed.
5. A new address with an identifier belongs in `test_esg_cross_tenant_sweep`.
6. Whoever adds a method reads its text, notes the fingerprint and adds the conditions to the **second** program as well.

## Before anybody uses it for a real project

| # | Who | What |
|---|---|---|
| 1 | Owner | Withdraw the exposed keys and confirm it (P01) |
| 2 | A specialist | Compare the conditions with the texts |
| 3 | A lawyer | National framework, data protection, wording of the pages |
| 4 | Owner | Name a registry, if one is wanted, and get its written interface |
| 5 | Owner | Decide whether outside opinions need a cryptographic signature |
| 6 | An outside tester | Security |

## Checks after a change

```bash
python tests/validation/carbon_planted.py      # planted errors
python tests/validation/carbon_speed.py        # speed, needs PostgreSQL
python tests/validation/write_wait.py          # does a save wait for demonstrations?
```
