# 01 — PostgreSQL Accounting Constraint & Migration Recovery

**Priority:** P0 (Accounting & Database Integrity)  
**Target Branch:** `upgrade/carbonos-v3-phase-01b`  
**Recovery Commit:** `69e8927` (`fix(database): reconcile ESG bill status constraints across PostgreSQL migrations`)

---

## 1. Root Cause Analysis

On baseline Phase 01B HEAD `896a3770a7655124d74c017f566d1ddae56ae3df`, remote CI `esg-ci` run `48002155939` (`backend` job `147259627569`) passed all 350 ESG tests on SQLite, OCR (`ben+eng`), grid derivation, and dMRV, but failed 7 of 350 tests in `ESG tests (PostgreSQL + Alembic migrations)` with:

```text
sqlalchemy.exc.IntegrityError: (psycopg2.errors.CheckViolation)
new row for relation "esg_bill_value" violates check constraint "ck_esg_bill_value_status"
```

### Why SQLite Passed While PostgreSQL Failed

- `tests/esg_harness.py` creates SQLite tables directly via `EsgBase.metadata.create_all(engine)`, reflecting the current SQLAlchemy models in `inference/esg_rag/ledger_models.py`.
- Against PostgreSQL (`ESG_TEST_DATABASE_URL`), `tests/esg_harness.py` runs `upgrade(TEST_DB)` through the Alembic migration chain (`0001` → `0013`).
- `inference/esg_rag/bill_service.py` (`enter_value`, line 563) inserts manual gap-fill rows into `esg_bill_value` with `source="manual"`, `status="entered"`, and `confirmed_by=principal.sub`.
- `inference/esg_rag/ledger_models.py` (line 50 & lines 654–657) included `'entered'` in both `ck_esg_bill_value_status` and `ck_esg_bill_value_reviewer`, but historical migration `inference/esg_migrations/versions/0007_bill_profiles_and_values.py` (lines 123–127) was never updated by a subsequent forward migration.

### Full `pg_constraint` vs `EsgBase.metadata` Audit

An exhaustive reflection audit against PostgreSQL `16.14` at Alembic revision `0013` compared every `CheckConstraint` declared in `EsgBase.metadata` against `pg_constraint` (`contype = 'c'`) across all 23 ESG tables and discovered **five** total drifts (two on `esg_bill_value`, three on `esg_scope3_record`):

| Table | Constraint | PostgreSQL at Revision `0013` | `ledger_models.py` Canonical Contract |
|---|---|---|---|
| `esg_bill_value` | `ck_esg_bill_value_status` | Missing `'entered'` | `status IN ('extracted','confirmed','corrected','entered','rejected','unmapped','derived','superseded')` |
| `esg_bill_value` | `ck_esg_bill_value_reviewer` | Missing `'entered'` (`confirmed_by` not required for `'entered'`) | `status NOT IN ('confirmed','corrected','entered','rejected') OR confirmed_by IS NOT NULL` |
| `esg_scope3_record` | `ck_esg_scope3_category` | Missing in migration `0012` | Enforces all 15 GHG Protocol Scope 3 category keys (`cat_1_purchased_goods` .. `cat_15_investments`) |
| `esg_scope3_record` | `ck_esg_scope3_method` | Missing in migration `0012` | `calculation_method IN ('supplier_specific','hybrid','average_data','spend_based')` |
| `esg_scope3_record` | `ck_esg_scope3_status` | Missing in migration `0012` | `status IN ('DRAFT','SUBMITTED','APPROVED','REJECTED','SUPERSEDED')` |

Note that `alembic.command.check` alone reported `"No new upgrade operations detected"` at revision `0013` because Alembic autogenerate does not compare PostgreSQL check constraint SQL expressions by default; our dedicated `pg_constraint` parity test closes that blind spot permanently.

---

## 2. Forward-Only Migration Implemented

Created forward migration `inference/esg_migrations/versions/0014_reconcile_bill_value_and_scope3_constraints.py` (`revision = '0014'`, `down_revision = '0013'`):

- Left historical migrations `0007` and `0012` completely untouched so existing PostgreSQL databases upgrade safely without history tampering.
- Used `op.batch_alter_table(...)` so both PostgreSQL (`ALTER TABLE ... DROP/ADD CONSTRAINT`) and SQLite table-recreate paths execute identically.
- Reconciled `ck_esg_bill_value_status` and `ck_esg_bill_value_reviewer` on `esg_bill_value`.
- Added `ck_esg_scope3_category`, `ck_esg_scope3_method`, and `ck_esg_scope3_status` on `esg_scope3_record`.
- Preserved clean `downgrade()` restoring the `0013` constraint definitions.

---

## 3. Dedicated Regression Tests Added

Created `tests/test_esg_bill_value_constraints.py` verifying:

1. **Incremental upgrade (`0013` → `0014`) preserving existing rows:** Seeds valid `esg_bill_value` rows under `0013`, asserts `'entered'` raises `IntegrityError` under `0013`, upgrades to `head` (`0014`), confirms pre-existing rows survive unchanged, and confirms `'entered'` with `confirmed_by` succeeds.
2. **Complete `BILL_VALUE_STATUSES` acceptance and invalid status rejection:** Inserts all 8 canonical statuses (`extracted`, `confirmed`, `corrected`, `entered`, `rejected`, `unmapped`, `derived`, `superseded`) and asserts invalid values (`verified`, `approved`, `bogus_status`) plus `'entered'` with `confirmed_by=None` raise `IntegrityError` at the DB engine level.
3. **Scope 3 enum constraints:** Verifies valid Scope 3 rows succeed while invalid `category` (`cat_99_invalid`) and invalid `calculation_method` (`guessed`) raise `IntegrityError`.
4. **Cross-tenant isolation:** Confirms composite FK `fk_esg_bill_value_bill` rejects attaching Org B's `BillValue` to Org A's `Bill` even in direct SQL.
5. **PostgreSQL `pg_constraint` parity guard:** When `ESG_TEST_DATABASE_URL` is PostgreSQL, asserts 1:1 check constraint name parity between `EsgBase.metadata` and `pg_constraint`, and verifies `'entered'` is present in both `ck_esg_bill_value_status` and `ck_esg_bill_value_reviewer`.

---

## 4. Local Isolated PostgreSQL 16.14 Verification Evidence

Executed against a disposable isolated local PostgreSQL `16.14 (Homebrew)` cluster (`127.0.0.1:55432`, torn down immediately afterward):

| Check | Engine | Result | Evidence |
|---|---|---:|---|
| Incremental `0013` → `0014` preserving existing rows + rejecting `'entered'` under `0013` (`pgcode 23514`) | PostgreSQL 16.14 | **PASS** | Verified directly on `esg_inc_test` |
| `alembic.command.check` at revision `0014` | PostgreSQL 16.14 | **PASS** | `No new upgrade operations detected.` |
| Targeted 7 previously failing + 10 bill/constraint tests (`test_esg_bill_estimate`, `test_esg_bill_gaps`, `test_esg_bill_value_constraints`) | PostgreSQL 16.14 | **17/17 PASS** | `Ran 17 tests in 6.173s — OK` |
| Full `test_esg*.py` discovery on clean `base` → `0014` DB | PostgreSQL 16.14 | **353/355 PASS** (only 2 local `test_esg_eval_harness` tests require `sentence-transformers`, which runs in CI) | `logs/postgres-esg-suite.log` (`0` CheckViolation errors) |
| SQLite incremental `0013` → `0014` + constraint suite | SQLite 3 | **4 PASS, 1 PG-only skip** | `tests.test_esg_bill_value_constraints` |
