# 03 — Universal 5-Dimension Data Provenance Contract

**Frontend Implementation:** `src/lib/provenance.js` + `src/components/ui/DataProvenanceBadge.jsx`  
**Backend Implementation:** `inference/esg_rag/provenance.py`  
**Automated Tests:** `tests/js/provenanceContract.test.mjs` (5/5 pass) & `tests/test_provenance_contract.py` (4/4 pass)

---

## 1. Five Independent Orthogonal Dimensions

CarbonOS enforces a single shared provenance schema across backend payloads and UI presentation so that live connectivity, data origin, external assurance, staleness, and methodology lineage are never conflated into a single deceptive badge:

| Dimension | Allowed Values / Schema | Semantics |
|---|---|---|
| **1. `origin`** | `live_observed`, `modeled`, `synthetic`, `demo_fixture`, `cached_snapshot`, `unavailable` | Where the underlying numbers physically came from. |
| **2. `verification`** | `externally_verified`, `internally_reviewed`, `draft_unverified`, `not_verifiable` | Independent assurance state (distinct from hash-chain integrity or live telemetry). |
| **3. `connectivity`** | `connected`, `degraded`, `offline`, `unconfigured` | Real transport reachability to the authoritative upstream system. |
| **4. `freshness`** | `{ observedAt / observed_at, maxAgeMs / max_age_seconds, status: "fresh" \| "stale" \| "unknown" }` | Timestamp age evaluated deterministically against `maxAge`. |
| **5. `lineage`** | `{ sourceSystem, methodology, factorVersion, evidenceRef }` | Traceable source system, calculation method, factor version, and external evidence reference. |

---

## 2. Hard Programmatic Invariants

Both `createProvenanceContract()` (JS) and `build_provenance()` (Python) enforce invariants structurally:

1. **No Live Badge on Non-Live/Stale/Offline Data (`canDisplayLiveBadge` / `can_display_live_badge`):**
   - Evaluates to `true` **only** when `origin === "live_observed"` AND `connectivity === "connected"` AND `freshness.status === "fresh"`.
   - Structurally impossible (`false`) for `synthetic`, `demo_fixture`, `modeled`, `cached_snapshot`, `unavailable`, `offline`, `degraded`, `unconfigured`, or `stale`/`unknown` timestamps.
2. **No External Verification on Synthetic/Demo/Unavailable Data:**
   - Any attempt to pass `verification="externally_verified"` with `origin` in `{"synthetic", "demo_fixture", "unavailable"}` is automatically downgraded to `"not_verifiable"` (or raises `ValueError` when `strict=True`).
3. **Evidence Reference Required for External Verification:**
   - `verification="externally_verified"` requires a non-empty `evidenceRef`/`evidence_ref`; otherwise it downgrades to `"draft_unverified"`.
4. **Unavailable Origin Cannot Claim Connected State:**
   - `origin="unavailable"` with `connectivity="connected"` is normalized to `connectivity="offline"` (or raises `ValueError` in strict mode).

---

## 3. Wired Adoption Surfaces

- `src/components/ui/DataProvenanceBadge.jsx` (`DataProvenanceBadge` & `IllustrativeDataWatermark`) accepts `contract` directly and routes through `resolveProvenanceDisplay(contract)`.
- Wired across: `HeroPipelineCard.jsx`, `LiveMetrics.jsx`, `ExecutiveShowcaseRow.jsx`, `OverviewDistrictSelector.jsx`, `SystemTelemetryCard.jsx`, `RegistryHeader.jsx`, `Technology.jsx`.
- Backend endpoints wired: `POST /api/esg/calculate/activity` (`inference/esg_rag/router.py`) and `run_dynamic_baseline_assessment()` (`inference/carbon_monitoring/baseline.py`).
