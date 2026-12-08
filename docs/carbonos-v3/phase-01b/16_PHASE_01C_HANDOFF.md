# 16 — Phase 01C Engineering & Design-System Handoff

**From:** Phase 01B (`upgrade/carbonos-v3-phase-01b`)  
**To:** Phase 01C (Design System Token Consolidation, Remaining Contrast Cleanup & Architecture Prep)  
**Prerequisite:** Do NOT start Phase 02 homepage redesign until Phase 01C completes design-system consolidation and operator cloud backend deployment is verified.

---

## 1. Ready Foundation Inherited from Phase 01B

- **Truthful Product & Provenance Baseline:** Universal 5-dimension provenance contract (`src/lib/provenance.js`, `inference/esg_rag/provenance.py`, `DataProvenanceBadge.jsx`) ready to plug into every Phase 01C/02 component.
- **Reliable API & Auth Layer:** Centralized `src/lib/apiClient.js`, single-flight fail-closed `src/lib/esgAuth.js`, real `/healthz` + `/readyz` on both FastAPI services, and zero unguarded `/carbon-monitoring` console errors.
- **Hardened Security & DB Boundaries:** Router-level RBAC on bill definitions/approvals, magic-byte upload checks, locked-period document immutability, clean production CSP (`vercel.json`), and live Django system check `farmers_ai.E001` enforcing FastAPI ownership of the 6 `farmers_ai_*` carbon tables.
- **Clean CI Pipelines:** Both `frontend-quality` and `esg-ci` remediated (`ubuntu-24.04` Playwright pin, `pypdf`, OCR bbox rescaling, `mutmut` path fix, `frontend-check --area all` green).

---

## 2. Explicit Open Items Handed to Phase 01C & Ops

1. **Operator Cloud Deployment Recovery (Ops Prerequisite):**
   - Restore/redeploy FastAPI backend (`inference/esg_app.py` / `inference/main.py`) on Render (or managed container host without free-tier spin-down), attach managed PostgreSQL, configure OIDC JWKS/issuer/audience + `ALLOWED_ORIGINS`, set `NEXT_PUBLIC_FASTAPI_API_URL` in Vercel, and verify live `GET /readyz == 200`.
   - Provision ClamAV malware scanning and S3 Object Lock (WORM) storage before retaining sensitive customer documents in production.
   - Separate PostgreSQL DB roles/schemas so the Django DB user lacks DDL privileges on the 6 FastAPI-owned tables at the database engine level.
2. **Remaining 12 Serious Contrast Nodes on `/platform/mrv-dashboard` (Phase 01C):**
   - Replace legacy `.text-mist/50` and `.text-mist/60` micro-labels in `src/views/platform/mrv/IotStationCard.jsx` with semantic high-contrast `text-fg-secondary` / `text-fg-muted` tokens to bring all **8/8** routes to **0 axe-core violations**.
3. **Mobile 4G LCP Further Optimization (`6,887 ms → < 2,500 ms`, Phase 01C/02):**
   - Convert static homepage marketing sections to Next.js Server Components to cut client JS hydration bundle (`~1.21 MB` transfer).
   - Add responsive `srcset` (`640w`, `1024w`, `1440w`) for hero WebP imagery and dynamically import below-the-fold Leaflet/GSAP widgets on intersection.
4. **Production RAG Official Corpus & Multilingual Embeddings (MLOps):**
   - Install `sentence-transformers` in local dev environments where full RAG retrieval eval is run, and ingest operator-licensed verbatim PDFs for GHG Protocol and Bangladesh DoE regulations.
   - Collect >=150 calibrated Bangladesh field/LiDAR ground plots before promoting any biomass estimator from `vvb_eligible: false` to assurance-grade use.
