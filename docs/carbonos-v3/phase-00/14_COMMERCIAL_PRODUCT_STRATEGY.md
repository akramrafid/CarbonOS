# 14 — Commercial Product Strategy

- **Audit Date:** 2026-12-08
- **Core Strategic Principle:** Do **not** attempt to sell all 15 modules to 10 customer segments simultaneously. Trying to serve RMG exporters, smallholder rice farmers, national ministries, commercial banks, and global carbon traders in v1 is the exact root cause of CarbonOS's current product fragmentation and credibility gap.

---

## 1. Customer Segment Suitability Assessment (10 Segments)

| Customer Segment | Pain Urgency (2026–2028) | Budget & Willingness to Pay | Current CarbonOS Fit | Recommended Priority |
|---|---|---|---|---|
| **1. Bangladesh RMG Exporters (Tier-1 / Large Groups)** | **Very High** — EU buyer Scope 3 mandates (H&M, Inditex, Marks & Spencer), Higg FEM verification, Bangladesh UN LDC graduation (late 2026), projected EU CBAM textiles expansion (~5% carbon tariff risk post-2030) | **High** (export survival budget; already pay \$10k–\$50k/yr to consultants & verifiers) | **Strongest Core Match** (`accounting.py` + DESCO/DPDC/Titas bill intake + dual-control audit trail) | **PRIMARY BEACHHEAD (Phase 1–5)** |
| **2. Textile Manufacturers (Spinning, Dyeing, Weaving — Tier-2)** | **High** — Energy-intensive (captive gas gensets, boilers, grid); Tier-1 exporters & EU brands increasingly require primary supplier data | **Medium–High** | **Strong Match** (Natural gas energy-basis GCV/NCV + diesel + steam + electricity already built in `accounting.py`) | **PRIMARY BEACHHEAD (co-targeted with Tier-1)** |
| **3. Heavy Industrial Factories (Steel, Cement, Fertilizers, Aluminum)** | **Immediate Legal Urgency** — EU CBAM definitive period live Jan 1, 2026 (certificate surrender Sept 2027) for any EU exports; domestic energy cost pressures | **High** | **Good Match** (`regulatory_exports.py` CBAM XML already exists; needs definitive schema + precursor accounting) | **SECONDARY WAVE (Phase 4–5)** |
| **4. Sustainability Consultants & Local Verifiers (e.g., Greenbud BD, Encotech)** | **High** — Spreadsheet data prep consumes 60–70% of engagement hours before actual assurance/advisory | **Medium** (Channel/Partner rev-share or multi-client seat license) | **Strong Channel Multiplier** (Multi-tenant org switching + external auditor read-only role) | **STRATEGIC CHANNEL PARTNER (Phase 3–5)** |
| **5. Independent Auditors (VVBs / ISO 14064 Bodies)** | **Medium** — Need tamper-evident evidence lineage & factor provenance | **Low direct SaaS spend** (Free Auditor Portal drives enterprise adoption!) | **Good Match** (SHA-256 bills + immutable snapshots) | **ECOSYSTEM ENABLER (Free Verifier Seats)** |
| **6. Commercial Banks (e.g., EBL, BRAC Bank, City Bank)** | **Rising** — Bangladesh Bank Sustainable Finance taxonomy, DEG/IFC green credit lines, PCAF financed emissions pilots | **Very High** (Long enterprise procurement cycle: 9–18 months) | **Low Today** (No PCAF Category 15 engine yet) | **WAVE 2 EXPANSION (Phase 7–9)** |
| **7. Energy Companies (IPP, Solar PPA, Utilities)** | **Medium** | **High** (Slow regulated sales) | **Low–Medium** (Supplier-specific emission factors & I-REC tracking) | **WAVE 2 / DATA PARTNER** |
| **8. Carbon Project Developers (Mangrove, AWD Rice, Cookstoves)** | **Medium** (Constrained by VCM trust & Article 6 LoA policy delays) | **Medium** (Project-financed, episodic) | **Low Today** (Synthetic dMRV models `vvb_eligible: false`; no real plot calibration) | **WAVE 3 (Phase 6–8 after real dMRV calibration)** |
| **9. NGOs & Multilateral Programs (UNDP, GIZ, BRAC)** | **Medium** | **Grant-driven** (High customization risk; traps startups in custom-project purgatory) | **Medium** (AgroCarbon / dMRV demos) | **SELECTIVE GRANT CO-FUNDING ONLY (for dMRV ground-truth plots)** |
| **10. Agricultural Organizations & Smallholder Farmers** | **High climate vulnerability**, **Very Low direct SaaS willingness to pay** | **Very Low** (Requires B2B/donor/offtake sponsor) | **Fragmented** (`HarvestGuard` + unverified ONNX models) | **DECOUPLE from core enterprise SaaS shell** |

---

## 2. Recommended Focused Initial Market (Beachhead GTM)

### The Beachhead: **Bangladesh Export-Oriented RMG & Vertically Integrated Textile Groups**
- **Exact Customer Profile (ICP):** Export RMG & composite textile groups operating **2–15 facilities** in Dhaka, Savar, Gazipur, Narayanganj, and Chattogram (250–300 LEED-certified green factories already exist in Bangladesh — proving budget & sustainability sophistication, yet almost all still compile Scope 1–2 GHG inventories in error-prone Excel spreadsheets!).
- **The Concrete Business Problem:** Every year, factory sustainability managers collect hundreds of monthly DESCO, DPDC, BREB, Titas Gas, and diesel generator receipts across multiple mills, struggle to defend emission factors to European brand buyers and Higg FEM / ISO 14064-1 verifiers, and face mounting CBAM/CSRD primary-data questionnaires.
- **Realistic, Defensible Differentiators:**
  1. **Native Bangladesh Utility Bill-to-Carbon Vault:** Trained & validated on real DESCO, DPDC, BPDB, BREB, and Titas Gas bills (Bangla + English) with bounding-box human verification and SHA-256 lineage.
  2. **Financial-Grade Dual-Control Governance:** `Preparer ≠ Approver`, immutable period locks, IPCC Approach 1 uncertainty, and zero unapproved default factors — built specifically to survive third-party ISO 14064-1 & brand assurance.
  3. **Local Pricing & Bilingual Operations:** Priced for South Asian export manufacturers (BDT & USD invoicing) with factory-floor Bangla support for facility data entry and English board/buyer exports.

---

## 3. Recommended Onboarding Workflow & Pricing Architecture

### 3.1 14-Day Guided Enterprise Onboarding (Zero-Friction to First Audit Pack)
1. **Day 1 (Org & Facility Setup):** Configure legal entities, factories, operational control/equity shares, and fuel/meter registers.
2. **Days 2–5 (Historical Bill Ingestion):** Bulk upload 12 months of DESCO/DPDC/Titas/diesel bills → automated OCR extraction → facility engineer confirms/corrects highlighted bounding boxes.
3. **Days 6–8 (Factor Governance):** Review cited emission factors (IPCC 2006 combustion + approved BD grid factor + I-REC certificates if any) → Sustainability Lead executes second-person approval.
4. **Days 9–12 (Calculation & Anomaly QA):** Run deterministic Scope 1 & 2 calculation, resolve missing-data blockers, inspect facility hotspots.
5. **Days 13–14 (Period Lock & Export):** Lock reporting period snapshot → invite external verifier (free read-only Auditor seat) → export GHG Protocol / ISO 14064-1 / buyer-ready pack.

### 3.2 Indicative Commercial Pricing Tiers (Subject to Market Validation)

| Tier | Target Customer | Indicative Pricing (USD / BDT Equiv.) | Core Included Modules |
|---|---|---|---|
| **Supplier Starter** *(Freemium / Low-Cost)* | Tier-2/3 textile mills invited by a Tier-1 group or buyer | Free (1 facility, Scope 1–2 basic) or **\$150/mo** (~৳18,000/mo) | Carbon Ledger (1 facility), Bill Intake (25 bills/mo), Buyer data-share export |
| **Factory Pro** | Single-to-multi-site RMG / Textile Exporter (up to 5 facilities) | **\$600 – \$1,200/mo** (~৳72k–৳145k/mo, annual contract) | Full Carbon Ledger (Scope 1–2 + Scope 3), Evidence Vault (S3 WORM), Dual-Control Factors, Compliance Hub (ISO 14064-1, Higg FEM prep, CBAM), 2 Free Auditor Seats |
| **Enterprise Group** | Conglomerates (5–30 facilities), Heavy Industry, Banks | **\$2,500 – \$6,000/mo** (Custom annual) | Multi-entity rollup, SSO/OIDC, Climate Copilot (tenant RAG), Decarbonization Simulator, Supply Chain Portal, ERP/API integrations, dedicated onboarding |
| **dMRV & Climate Atlas Add-On** *(Wave 3, post-calibration)* | Verified carbon project developers & institutional portfolios | Per-project / per-hectare annual fee (only after real-data VVB validation) | Calibrated satellite dMRV, ground-truth plot registry, Verra/JCM export dossiers |

---

## 4. Enterprise Adoption Barriers & Honest Mitigations

1. **Trust Deficit from Prototype Claims:** Any factory compliance director seeing fake `AUDITED` badges, `12,408 IoT nodes`, or `PEOPLE'S REPUBLIC OF BANGLADESH` headers on demo data will immediately distrust CarbonOS. **Mitigation:** Execute P0 Truthfulness & Honesty cleanup in Phase 1 before any commercial pilot.
2. **Missing Authoritative Bangladesh Grid Emission Factor:** Factories cannot lock compliant Scope 2 inventories without a defensible, cited BD grid average factor. **Mitigation:** Prioritize procuring official BPDB / Petrobangla / IFI / Ember source files (`factors/bd_grid/sources/`) with an accredited local engineering partner (e.g., BUET / Encotech) in Phase 4.
3. **Fear of Data Leakage to Competitors/Regulators:** Factory owners guard production volumes and fuel spend closely. **Mitigation:** Publish a clear Data Processing Agreement (DPA), tenant-isolated S3 encryption, optional zero-external-LLM mode (deterministic accounting works 100% without Gemini!), and SOC 2 readiness roadmap.
4. **Consultant Incumbency:** Local consultancies can block software if positioned as a threat. **Mitigation:** Partner with consultancies (`Greenbud BD`, `Encotech`, Big-4 Dhaka ESG practices) via a multi-client Partner Workspace so CarbonOS makes their audits 3× faster.
