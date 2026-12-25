# 03. Ledger integrity

Methodology `carbonos-ghg-scope12-1.4`, report schema `carbonos.esg.report/3`. Main commit: `d7a09b4`.

## What was wrong and what happens now

| Defect | Before | Now |
|---|---|---|
| **C-03** | A period could be locked after a change of ownership, with figures from before the change | Dated ownership is part of the input fingerprint. Locking calculates the fingerprint again and refuses a stale run |
| **C-04** | A period locked while Scope 3 records were waiting | Locking is refused. A record can be excluded only by a second person, with a written reason that appears in the report |
| **C-05** | The application could change its own audit trail and locked reports | Database triggers refuse UPDATE and DELETE. Events form a SHA-256 chain that a separate script can check |
| **H-03** | The date on which control was acquired was ignored | Each record uses the ownership in force on its own dates. A record that crosses a change must be split |
| **H-04** | One person could reopen a locked period | Two people are always needed |
| **M-05** | Editing a draft skipped the checks made at creation | The same checks run again |

## Tests

| Test | Shows |
|---|---|
| `test_ownership_added_after_calculation_blocks_the_lock` | C-03 |
| `test_pending_scope3_blocks_the_lock`, `test_exclusion_needs_an_independent_reviewer_and_reaches_the_report`, `test_preparer_cannot_exclude_their_own_record` | C-04 |
| `test_application_role_cannot_change_or_delete_history`, `test_owner_tampering_is_found`, `test_owner_change_to_a_locked_report_is_found`, `test_standalone_verifier_agrees` | C-05 |
| `test_control_date_decides_which_bills_count`, `test_esg_inclusion_share.py` (8 tests) | H-03 |
| `test_one_person_can_never_reopen_a_locked_period` | H-04 |
| `test_uncommitted_edit_and_lock_cannot_both_win` (PostgreSQL) | An edit and a lock at the same moment |
| `test_simultaneous_events_keep_one_chain` (PostgreSQL and SQLite) | Requests at the same moment keep one chain |

All are in `tests/test_esg_p01_ledger.py` unless another file is named.

## Old locked reports are not touched

`test_report_locked_under_1_3_stays_readable_and_unchanged` loads a report locked under method 1.3 and checks that its content and hash are the same byte for byte. The new method applies to new calculations only.

**One old error stays visible.** Reports locked under schema 2 name per-facility figures `_kg`, but the values are tonnes. Anyone who reads that field gets a figure 1,000 times too small. The organisation totals are correct. Schema 3 uses the right name (`3a042fa`). We did not rewrite old reports; anyone who used the per-facility field of an old export should be told.

## Found in the last week of P01

- **SQLite only:** two requests in one organisation at the same moment could read the same end of the chain. The second got an error 500. Nothing wrong was stored, because a unique constraint refused it. Fixed in `dc52dfb`, with a test that fails without the fix.
- **Demonstration only:** loading several demonstration workspaces back to back kept other writers waiting until they failed. Fixed in `ea01a0a`.

## Limits

- The database owner can still switch the triggers off. The chain then shows that something changed, but only if someone keeps a copy of an earlier head. **Use a separate database role for migrations in production**, and store the chain head outside the system. This is a deployment step.
- Known accounting defects that belong to P02 remain: shared factors are treated as independent in the uncertainty (H-02), the energy balance omits on-site generation and exports (H-05), the cumulative base-year test (M-01), unknown uncertainty in the combined total (M-02), and Scope 3 without equity share (M-03). Every screen and report that shows a ± range now says that the real range is wider.
- No outside body has reviewed the method or the code.
