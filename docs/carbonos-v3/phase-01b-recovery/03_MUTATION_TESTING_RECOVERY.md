# 03 — Mutation Testing & Hypothesis Compatibility Recovery

**Target Module:** `inference/esg_rag/accounting.py` (Acceptance Gate A4: mutation score `>= 80.0%`)  
**Tooling:** `mutmut==3.8.0`, `pytest<9`, `hypothesis==6.122.3`  
**Recovery Commits:**
- `28c837a` (`fix(ci): restore reproducible accounting mutation testing`)
- `abb1bf5` (`test(accounting): add unit coverage for Scope 3, GRI 302-1, and Ch. 5 accounting`)

---

## 1. Root Cause #1 — `HealthCheck.differing_executors` Under `mutmut==3.8.0`

On baseline HEAD `896a377` (`esg-ci` run `48002155939`, job `147259627663`), `mutmut run` failed during `"Running clean tests"` on the first alphabetical `@given` test method:

```text
FAILED tests/test_esg_properties.py::UnitProperties::test_a_unit_of_another_dimension_is_always_rejected
hypothesis.errors.FailedHealthCheck: The method UnitProperties.test_a_unit_of_another_dimension_is_always_rejected
was called from multiple different executors.
```

### Diagnosis & Local Reproduction

- `mutmut==3.8.0` invokes `pytest.main(...)` multiple times inside the same Python process (first during stats collection, then during clean-test verification and forked mutant execution).
- Each `pytest.main(...)` invocation instantiates a fresh `unittest.TestCase` instance (a distinct Hypothesis executor), causing Hypothesis `6.122.3` to fail `HealthCheck.differing_executors` on the second in-process run.
- Reproduced identically on macOS by invoking `pytest.main(...)` twice in one Python process (`rc1 = 0`, `rc2 = 1` with the exact `FailedHealthCheck` traceback).

### Architectural Fix (`28c837a`)

- In `tests/test_esg_properties.py`, scoped **ONLY** `HealthCheck.differing_executors` to the existing `HYPOTHESIS_PROFILE=mutation` profile (which already configures `database=None` and `derandomize=True`, eliminating the replay hazard that `differing_executors` guards against).
- Left the default `"ci"` profile (`max_examples=100`, strict health checks) completely untouched so every normal `pytest`/`unittest` run and `esg-ci.backend` (SQLite + PostgreSQL) enforces full Hypothesis health checks.
- Verified locally with back-to-back in-process `pytest.main(...)` (`95 passed` × 2, `rc1=0, rc2=0`) and strict `"ci"` profile (`19 passed` in `15.02s`).

---

## 2. Root Cause #2 — Real 511-Mutant `no_tests` Coverage Gap Exposed by First Clean `mutmut` Run

When `28c837a` + `df9ebb6` ran on GitHub Actions (`esg-ci` run `48067103267`, job `147479879769`), `mutmut run` completed all `2,369` mutants cleanly and `tests/mutation/score.py --minimum 80` reported:

- **Total:** `2,369` | **Killed:** `1,438` | **Timeout:** `3` | **Survived:** `417` | **`no_tests`: `511`** | **Score:** **`60.83%`** (below `80%` gate).

Inspecting the downloaded `not-killed.txt` artifact revealed that all `511` `no_tests` mutants belonged to **five** newer deterministic accounting functions added to `accounting.py` without unit tests in `tests/mutation/pyproject.toml`:

| Function in `inference/esg_rag/accounting.py` | Baseline `no_tests` Mutants (`df9ebb6`) |
|---|---:|
| `energy_consumption_summary` (GRI 302-1) | `202` |
| `calculate_scope3` (GHG Protocol Scope 3 Cat 1–15) | `132` |
| `time_weighted_inclusion_share` (Ch. 5 dated ownership) | `67` |
| `evaluate_base_year_recalculation` (Ch. 5 significance test) | `64` |
| `combine_scope123_uncertainty` (IPCC 2006 Approach 1 quadrature) | `46` |
| **Total Untested Mutants** | **`511`** |

### Fix (`abb1bf5`) — Strengthened Accounting Test Suite (Zero Threshold Lowering)

- Authored `tests/test_esg_accounting_extended.py` (`13` focused deterministic unit test methods running in `0.002s`) thoroughly testing all five functions plus boundary/error guards in `normalize`, `convert`, `heating_value_mj_per_m3`, `_generator_checks`, `uncertainty_summary`, and `calculate`.
- Added `"tests/test_esg_accounting_extended.py"` to `tests/mutation/pyproject.toml`.
- Preserved `--minimum 80` in `.github/workflows/esg-ci.yml` and `tests/mutation/score.py` untouched.

---

## 3. Verified Mutation Results Before vs. After (Remote CI Artifact)

Artifact archived at `docs/carbonos-v3/phase-01b-recovery/logs/mutmut-cicd-stats.json` and `logs/mutmut-not-killed.txt` from `esg-ci` run `48071312514` (`mutation` job `147494591380` on `abb1bf5`):

| Metric | Baseline (`896a377`, Run `48002155939`) | Intermediate (`df9ebb6`, Run `48067103267`) | Final Recovery (`abb1bf5`, Run `48071312514`) |
|---|---:|---:|---:|
| **Total Mutants** | N/A (crashed in clean tests) | `2,369` | **`2,369`** |
| **Killed** | N/A | `1,438` | **`1,938`** (`+500`) |
| **Timeout** | N/A | `3` | **`3`** |
| **Survived** | N/A | `417` | **`428`** |
| **`no_tests`** | N/A | `511` | **`0`** (`-511`) |
| **Suspicious / Skipped / Segfault** | N/A | `0 / 0 / 0` | **`0 / 0 / 0`** |
| **Mutation Score `(killed + timeout) / (total - skipped)`** | **FAILED** | `60.83%` (FAIL `< 80%`) | **`81.93%` (PASS `>= 80%`)** |
| **Gate Decision (`--minimum 80`)** | **FAIL** | **FAIL** | **PASS** |
