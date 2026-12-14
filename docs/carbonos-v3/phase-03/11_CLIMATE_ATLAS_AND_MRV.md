# 11 — Climate Atlas and Digital MRV

Route `/carbon-monitoring` (nav status: needs setup). Commits: `bc9a125` (missing ≠ zero), `9ca31cd` (claims),
`d49390e` (server integration), `1a31053` and `55afd23` (review follow-ups).

## 1. Server analysis integration (P0)

### The actual contract (read from code, not from the interim report)

| Step | Endpoint | Auth | Response |
| :--- | :--- | :--- | :--- |
| Submit | `POST /api/carbon/analyze` (form: `polygon_geojson`, `start_date`, `end_date`, `analysis_type`, `project_name`) | `require("write")`, rate-limited | `{ job_id, status: "pending", queue_backend, message, project_name }` — **no figures** |
| Result | `GET /api/carbon/jobs/{job_id}` | `require("read")`, filtered by `organization_id` (404 across tenants) | `_serialize_job`: `status` ∈ pending/running/completed/failed; `result` (numbers or null, `eo_summary`), `baseline`, `provenance` (`data_source`, `gedi_tree_height_source`, `model_type`, `model_version`, `model_trained_on`, `satellite_scene_ids`, `record_hash`, `chain_index`) |

Before Phase 03 the UI fired the POST, ignored the answer, and showed a browser calculation instead.

### What the UI does now (`src/features/carbon-monitoring/constants/analysisContract.js`, `hooks/useCarbonTelemetryData.js`)

1. **Submit to analysis server** posts the boundary; **poll** `/jobs/{id}` every 2 s up to 90 s (each call ≤ 15 s).
2. `parseAnalysisJob` validates the job. Each numeric field is: a finite number (kept, **0 stays 0**), `null` (kept
   null → "Not available"), **absent** (null, and listed in `missingFields`), or anything else → the whole response
   is **malformed** and nothing is shown.
3. Outcomes `completed`, `empty` (completed without a result), `failed`, `timeout`, `malformed`, `unavailable`
   (5xx, network, 429), `unauthorized` (401/403), `cancelled` each produce a specific message and **no figures**.
   A persistent `role="alert"` line keeps the last failure on screen.
4. **Stale responses**: a newer request aborts the old one (sequence check); drawing or choosing another boundary
   aborts the in-flight request; unmount aborts; a result is dropped if the session's subject changed while it ran
   (each new isolated demo session is a different tenant). Background dashboard/history loads cannot overwrite a
   result the user just obtained.
5. The result is labelled by what the server declares: *"Server estimate (model version), data source X; pixels
   not extracted from imagery"* or, only when the server reports `eo_pixel_verified` for a pixel source,
   *"from satellite pixels (source); not independently verified"*. Nothing is ever labelled verified or assured.

### Null-vs-zero contract

| Server value | Display | Example |
| :--- | :--- | :--- |
| `0` | `0` | `net_creditable_tco2e: 0` → "0 tCO₂e" |
| `null` | Not available | no baseline computed |
| field absent | Not available (recorded as missing) | older server version |
| wrong type (`"41234.5"`, `NaN`) | response rejected as malformed | — |
| total of pools with one missing | Not available (no partial sum) | — |

### Sample figures removed

No sample dashboard (450,000 tCO2e, **228,370 creditable**), sample jobs, sample alerts, fictional co-signatures
("Consensus Validated"), sample verification tasks or invented fallbacks (3,800.5 ha, 10,420 ha belt, 18 % buffer)
remain. `tests/js/atlasAnalysisContract.test.mjs` scans `src/` and fails if `228370`, the removed constants or the
fixed "17 blocks" chain label reappear.

## 2. Browser estimate (explicit, method-limited)

* Separate action **Run browser estimate**; never runs on its own and never replaces a server result.
* The "IPCC Tier 1" label was **not supported**: the eco-zone biomass ranges (`geoUtils.getBangladeshEcoZone`) have no
  cited source and the carbon fraction is 0.475, not the IPCC 2006 default 0.47. It is now called a *browser
  default-factor estimate* (method: range midpoint × 0.475; BGB by root-to-shoot 0.49 mangrove / 0.24 otherwise;
  tCO2e above-ground only).
* It carries **no** counterfactual, buffer, creditable volume, confidence, uncertainty or soil carbon, stays out of
  history and dashboard totals, and **cannot be exported, signed or used for a dossier** (`isExportable`).

## 3. Unsupported claims removed (P0)

| Claim | Where | Now |
| :--- | :--- | :--- |
| "Sentinel-2 MSI + GEDI LiDAR spaceborne model" for every AGB | `MultiPoolStockCard` | Pool notes follow the run's origin |
| "IPCC Tier-3 Multi-Pool", soil "sediment core 100 cm, bulk density 0.82" | `MultiPoolStockCard`, `BiomassVerraStrip`, `VvbAttestationCard` | Removed / "reference" |
| "calibrated against SRTM + GEDI LiDAR" | `layerConfig.js` legend | Calibration as recorded per run |
| Sentinel-1/2 badges LIVE for every run | `RemoteSensingCard` | LIVE only with server-extracted pixels; canopy height shows the recorded source ("formula proxy … not a LiDAR reading" or GEDI L2A rh100 via Earth Engine) |
| GEDI LiDAR in VM0047 export, Forest-Department calibration and lab soil analysis in JCM | `registry_export.py`, `jcm_connector.py` | From provenance; GEDI only when `gedi_l2a_rh100_gee` |
| "Verified through GEDI … certified … audit rating" | demo inset studio | Explicit illustrative statement |
| `model_trained_on: "NFI-Sovereign-Ground-Truth"` default | `mockData.js` | Unknown until the server answers (server: `synthetic-v1`) |
| "attests … IPCC Tier-3 compliance" | sign modal | Reviewer signature, not verification |
| Overview captions "±4.2 % uncertainty", "Photosynthetic canopy active", "Sentinel-2 10 m calibrated index", "Total mitigated climate footprint" shown beside "Not available" | `BiomassStatCards` (found in the QA screenshots) | Captions follow server data: the server's own margin of error or "No uncertainty reported"; stock "not a credit or a reduction" |
| Tabs and header badge LIVE with no carbon backend | `CarbonMonitoring.jsx` | LIVE only when the server is up **and** `/api/carbon/dashboard` loaded; otherwise "NOT CONNECTED" / "Analysis server not connected" |
| Confidence 0.94 | — | Not present in Atlas; the remaining `0.94` in `AtlasBenchmarkStudio.jsx` is an OCR-extraction benchmark score, unrelated |

Legitimate references remain where lineage supports them: the server queries GEDI L2A monthly rasters through Earth
Engine **when configured** and records `gee_live` / `gedi_l2a_rh100_gee`.

Semantic regression coverage (not a word filter): `tests/e2e/phase03-atlas.spec.ts` "sensor and canopy-height claims
follow the run's recorded lineage" renders a simulated run (no LIVE sensors, proxy named) and a GEDI-recorded pixel run
(GEDI named, still "not independently verified"); `tests/test_dmrv_atlas_contract.py` checks the VM0047 and JCM exports
name LiDAR only when the run's provenance does.

## 4. Evidence

| Evidence | Kind | Result |
| :--- | :--- | :--- |
| `tests/js/atlasAnalysisContract.test.mjs` (11 tests) | mock contract | pass |
| `tests/e2e/phase03-atlas.spec.ts` (11 tests, desktop-chromium) | browser, **intercepted API** (mock) | pass locally; CI in doc 19 |
| `tests/test_dmrv_atlas_contract.py` (5 tests) | **real API** (local FastAPI app, temporary DB): ack has no figures; fixture shape/types equal `_serialize_job`; cross-tenant 404; viewer cannot submit; exports follow lineage | pass |
| Real external EO integration | — | the local run reached public STAC without credentials and returned `stac_live` pixels; Copernicus/GEE credentialed integration **not evaluated** (no authorized credentials in CI) |

## 5. Known limitation (not changed — accounting formula)

When the estimator returns no prediction interval, the server derives the relative margin of error and conservative
creditable volume from an assumed ±15 % band (`router.py`, `c_low_90`/`c_high_90` fallback) while storing
`carbon_lower_90/upper_90` as null. The UI shows the stored nulls and the server's RME as reported. Changing the
fallback is an accounting-method decision for the owner (Phase 04 handoff, doc 21).
