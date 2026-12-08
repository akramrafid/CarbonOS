# 01 — Baseline Verification Report

- **Verification Date:** 2026-12-08
- **Repository:** `https://github.com/akramrafid/CarbonOS`
- **Production Reference:** `https://carbon-os-beta.vercel.app/`
- **Integration Branch Created:** `upgrade/carbonos-v3-phase-01a` (branched directly from verified `origin/main`)

---

## 1. Remote Git State Verification (`git fetch origin --prune` & `git ls-remote --heads origin`)

| Remote Branch | Verified Remote SHA | Reported in Phase 0? | Delta Since Phase 0 |
|---|---|---|---|
| `origin/main` | `0e8a59abe6dbe27f65021d0379e2330be50c9e60` | Yes (`0e8a59abe6dbe27f65021d0379e2330be50c9e60`) | **0 commits (unchanged)** |
| `origin/audit/carbonos-v3-phase-00` | `52afcf321676c876a6efac5c70160fc424beedb0` | Yes (`52afcf321676c876a6efac5c70160fc424beedb0`) | **Exact match** |
| `origin/integration/unify-main` | `7ece7279c43c6826560316917348d2840acdadab` | Yes (`4` commits ahead of `origin/main`) | **Verified exact (4 commits)** |
| `origin/Asif` | `375ecf2cbab4ce000442fcddf1552be42c95f1eb` | Yes (`36` commits ahead of `origin/main`) | **Verified exact (36 commits)** |
| `origin/latest-ui-haul` | `bab4ed75b6344675bf7bf98db7a49433b0132de2` | Merged into `main` | Unchanged |
| `origin/ui-overhaul` | `48a2f63b8345b54ae757e634c3c4d2f5bb818f1c` | Ancestor of `main` | Unchanged |
| `origin/esg/bd-scope12-verifier-inventory` | `5bd3ba898b5702a54849b173c2f7c0ab844b8ae7` | Ancestor of `main` | Unchanged |
| `origin/esg/p0-security-baseline` | `e96594f327ae90fcc557bf37c0308e40c3528bce` | Ancestor of `main` | Unchanged |

**Baseline Delta Verdict:** `origin/main` has **not changed** since Phase 0 (`0e8a59abe6dbe27f65021d0379e2330be50c9e60`). No delta-baseline rewrite is required; all Phase 0 structural findings remain valid against `origin/main`.

---

## 2. Phase 0 Audit Artifact Validation (`audit/carbonos-v3-phase-00` @ `52afcf3`)

Verified directly on local checkout of `audit/carbonos-v3-phase-00`:
- **18 / 18 Mandatory Audit Documents Present:** `docs/carbonos-v3/phase-00/00_EXECUTIVE_SUMMARY.md` through `17_PHASE_00_EVIDENCE_MANIFEST.md` (all non-empty, 5 KB to 20 KB each).
- **3 / 3 Raw Machine Logs Verified:** `live-browser-audit.json` (56.5 KB), `live-cwv-metrics.json` (1.9 KB), `npm-audit.json` (9.2 KB — re-verified locally in Phase 01A: exact 11 vulnerabilities = 7 High, 4 Moderate).
- **27 / 27 Live Production Screenshots Verified:** Exact count matches `03_VISUAL_UX_AUDIT.md` and `17_PHASE_00_EVIDENCE_MANIFEST.md` (`7` homepage viewports + `13` desktop routes + `7` mobile routes).
- **Key Phase 0 Claims Re-Verified in Phase 01A:**
  - `npm audit` baseline: **Confirmed** (`11` total: `7 High`, `4 Moderate`, `0 Critical`).
  - `tsc --noEmit` checking `0` app files: **Confirmed** (`tsconfig.json` has `strict: false`, no `checkJs`, 0 `.ts`/`.tsx` app files).
  - SQLAlchemy vs Django table collision: **Confirmed** — exact overlap on **6 tables** (`farmers_ai_analysisjob`, `farmers_ai_carbonalert`, `farmers_ai_carbonreport`, `farmers_ai_carbonresult`, `farmers_ai_satellitelayer`, `farmers_ai_uploadedboundary`).
  - Commit `d4545ac` status: **Nuance Discovered & Corrected** — `_check_source_document` + `visible_document_filter` were already squash-ported into `origin/main`, while its Pydantic `Field(None, min_length=1, max_length=36)` boundary check and regression test `tests/test_esg_evidence_links.py` were missing (both now reconciled and verified in Phase 01A).
