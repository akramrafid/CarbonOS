# 13 — Comprehensive Feature-Gap Matrix

- **Access & Verification Date:** 2026-12-08
- **Evidence Standard:** All competitor capabilities below reflect **publicly available product documentation and announcements** accessed on `2026-12-08`. CarbonOS ratings reflect **verified repository & live browser evidence** (`main` @ `0e8a59a`).

---

## 1. Enterprise Platform Capability Gap Matrix

**Legend:** `●` Production-Verified / Industry Leader | `◐` Partial / In Progress | `○` UI-Only / Demo / Missing | `—` Not Core Focus

| Capability Pillar | CarbonOS (Current `main`) | Watershed (`watershed.com`) | Persefoni (`persefoni.com`) | Sweep (`sweep.net`) | Climate TRACE (`climatetrace.org`) | Pachama (`pachama.com`) | Verra Registry (`registry.verra.org`) | StepChange / Sprih (South Asia) | Priority Gap to Close |
|---|---|---|---|---|---|---|---|---|---|
| **Scope 1 & 2 Deterministic Ledger** | **◐** (Strong `accounting.py`, live API offline, BD grid PDFs missing) | **●** | **●** | **●** | **—** (Asset-level) | **—** | **—** | **●** | **P0:** Fix live hosting, source BD grid factors, retire duplicate `SaaSDashboard`. |
| **Scope 2 Dual Reporting (Loc + Mkt)** | **●** (Engine implements full hierarchy + I-RECs) | **●** | **●** | **●** | **—** | **—** | **—** | **●** | **P1:** Expose I-REC/PPA workflow clearly in unified UI. |
| **Scope 3 (Cat 1–15) & Supplier Portal** | **○** (`NOT_INCLUDED` on `main`; unmerged on branch; no supplier portal) | **●** | **●** | **●** | **—** | **—** | **—** | **●** | **P1 (Phase 4 & 7):** Merge Scope 3, add RMG Tier-2 supplier data portal. |
| **Utility Bill OCR & Evidence Vault** | **◐** (Strong YAML/SHA-256 governance; 0 real bill evals; local disk storage) | **●** | **●** | **●** | **—** | **—** | **—** | **●** (Sprih Smart OCR) | **P0 (Phase 4):** Validate on 50+ real DESCO/DPDC/Titas bills; move to S3/R2. |
| **Dual-Control & Verifier Audit Trail** | **●** (`Preparer ≠ Approver`, immutable snapshots) | **●** | **●** | **●** | **—** | **◐** | **●** | **●** | **P1:** Add external VVB read-only auditor portal & DB-level WORM triggers. |
| **Compliance Exports (CBAM / IFRS S2 / ISO / GRI)** | **◐** (CBAM transitional XML + disclosure catalog; no definitive 2026 CBAM / ISO pack) | **●** (SB 253/261, CSRD) | **●** (PCAF, SEC, CSRD) | **●** (CSRD/ESRS, ISSB, GRI) | **—** | **—** | **●** (VCS) | **●** (BRSR, GRI, CBAM) | **P1 (Phase 4):** Definitive EU CBAM 2026–27 + ISO 14064-1 + Higg FEM export pack. |
| **AI Copilot / Evidence-Grounded RAG** | **○** (`eval_results.json`: RAG `0.0`, injection `FAIL 3/4`) | **●** | **●** (Analytics Agent) | **●** (AI mapping/narrative) | **—** | **—** | **—** | **●** (INARA AI) | **P0 (Phase 5):** Ingest verbatim official corpus, multilingual embeddings, 100% injection pass. |
| **Decarbonization Planning & MACC** | **○** (Static `-15%` chart only) | **●** | **◐** | **●** | **—** | **—** | **—** | **◐** | **P2 (Phase 7):** Bottom-up RMG abatement simulator (solar, boiler, I-REC). |
| **Geospatial Climate Atlas & Satellite dMRV** | **◐** (STAC client + MapLibre UI; synthetic models `vvb_eligible: false`; random baselines/fire alerts) | **—** | **—** | **—** | **●** (300+ satellites) | **●** (Satellite + LiDAR) | **◐** (dMRV integration) | **—** | **P2 (Phase 6):** Real ground-truth plot calibration, real donor time-series, remove fake alerts. |
| **Carbon Registry & Asset Lifecycle** | **○** (Local Django mirror + sandbox; unverified DoE badge) | **◐** (Marketplace) | **—** | **—** | **—** | **●** (Verra dMRV pilot) | **●** (VCS/VCU lifecycle) | **—** | **P3 (Phase 8):** VVB-ready dossier exports; live bridge strictly gated on signed MOUs. |
| **Financed Emissions (PCAF) & Green Finance** | **○** (Missing) | **◐** | **●** (Market leader) | **◐** | **—** | **—** | **—** | **●** (StepChange PCAF) | **P3 (Phase 9+):** Expand to Bangladesh banks after RMG ledger traction. |
| **Bangladesh Local Billing & Bilingual UX** | **◐** (DESCO/DPDC/Titas YAML profiles; only 3.5% Bangla UI) | **○** | **○** | **○** | **○** | **○** | **○** | **○** (India-focused) | **KEY DIFFERENTIATOR:** Double down on 100% EN/BN parity & native BD utility/Higg FEM workflows. |
| **Interface Craftsmanship & Web Performance** | **○** (Split brand, bottom nav overlap, 3.64 MB `/`, truncated KPIs) | **●** | **●** | **●** | **●** | **●** | **◐** | **◐** | **P0 (Phase 1–3):** Linear/Stripe/Vercel craftsmanship + Obsidian Forest/Editorial Ivory design system. |

---

## 2. Public Source URLs & Access Dates

| Platform / Source | URL | Access Date | Scope Observed |
|---|---|---|---|
| Watershed | `https://watershed.com/` | 2026-12-08 | Public product & compliance documentation |
| Persefoni | `https://www.persefoni.com/` | 2026-12-08 | Public product, PCAF & Persefoni Pro positioning |
| Sweep | `https://www.sweep.net/` | 2026-12-08 | Public ESG, CSRD & supplier engagement docs |
| Climate TRACE | `https://climatetrace.org/` | 2026-12-08 | Public satellite emissions methodology & open data |
| Pachama | `https://pachama.com/` | 2026-12-08 | Public remote-sensing dMRV & Verra pilot coverage |
| Verra Registry | `https://registry.verra.org/` & `https://verra.org/` | 2026-12-08 | Public registry modernization & VM0047 v1.1 status |
| Mapbox | `https://www.mapbox.com/` | 2026-12-08 | Public 3D geospatial visualization patterns |
| Linear / Stripe / Vercel | `https://linear.app/`, `https://stripe.com/`, `https://vercel.com/` | 2026-12-08 | Public UI craftsmanship, storytelling & performance standards |
| Bangladesh & South Asia Peers | `encotechbd.com`, `greenbudbd.com`, `stepchange.earth`, `breatheesg.com`, `sprih.com`, `terrascope.com`, `carbonminus.com` | 2026-12-08 | Public regional positioning & compliance coverage |
