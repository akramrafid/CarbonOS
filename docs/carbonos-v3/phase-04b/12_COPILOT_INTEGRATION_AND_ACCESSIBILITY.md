# Phase 04B — Copilot UI Integration, Visual Verification, and Accessibility (Gate I)

## 1. Integration Scope (Existing Climate Copilot Only)

Phase 04B upgraded the existing Climate Copilot inside `/platform/esg?section=copilot` without creating a separate application, altering marketing routes, or changing Evidence Vault safe PNG previews:

- **`src/views/platform/esg/EvidenceAssistantPanel.jsx`** (remains dynamically imported by `WorkspaceSection.jsx` — **0 KB added to initial ESG overview / landing bundles**):
  - **Read-Only Governance Bar (`data-copilot-governance-bar`):** Displays `READ-ONLY ADVISORY` (`শুধু-পঠনযোগ্য পরামর্শমূলক`), active organization name, active reporting period badge, and explicit `Demo Summary` badge when in a demo workspace.
  - **Active Corpus & Readiness Card (`data-copilot-corpus-status`):** Calls `GET /api/esg/copilot/status` and displays `PARTIAL_OFFICIAL_IPCC_ONLY`, `Official PDFs: 2/6`, active retrieval method (`candidate_r2_cpu_bilingual_rerank`), tenant doc count, the exact 4 missing official PDF filenames (`Bangladesh_Updated_NDC_2021.pdf`, `ECR_2023_Gazette_Official.pdf`, `GHG_Protocol_Corporate_Standard.pdf`, `GHG_Protocol_Scope2_Guidance.pdf`), and `"Deterministic extractive fallback (external LLM disabled)"`.
  - **Live Copilot Ask & Cancellation:** Submits to `POST /api/esg/copilot/ask` with active `reporting_period_id` and `AbortController` cancellation (`Cancel search` button + polite `aria-live="polite"` status announcement).
- **`src/views/platform/esg/EvidenceAnswer.jsx`**:
  - Renders **atomic grounded claims** (`Grounded claims` / `প্রমাণভিত্তিক বক্তব্য`) with keyboard-focusable `[C1]`/`[C2]` citation jump buttons that shift focus cleanly to the matching `tabIndex={-1}` source card while respecting `prefers-reduced-motion: reduce`.
  - Renders explicit **namespace provenance pills** (`Official IPCC PDF`, `Demo Summary`, `Tenant Private`) on every citation card.
  - Renders **typed refusal reason pills** (`Reason: injection_blocked`, `unavailable_source`, `absent_evidence`, etc.), **edition conflict banners**, **read-only tool trace chips** with safe internal links (`/platform/esg?section=*` validated prefix), and collapsible **Limitations & scope**.
  - Strictly escapes/renders plain text via React text nodes — **zero** `dangerouslySetInnerHTML` or unsanitized HTML rendering.
- **`src/content/workspace/workspaceI18n.js`**:
  - Added full EN/BN parity keys under `workspace.copilot.*`, verified by automated JS parity tests (`tests/js/copilotPhase04b.test.mjs` & `tests/js/workspaceI18n.test.mjs`).

---

## 2. Browser Screenshots & Manual Visual Inspection (EN/BN × Dark/Light)

Four real Chromium (`1440×1080`, full-page) screenshots were captured against the live Next.js production build + FastAPI ESG backend (`tests/e2e/phase04b-copilot-rag.spec.ts` with `PHASE04B_CAPTURE_SCREENSHOTS=1`) and manually inspected:

| State | Screenshot Artifact | Manual Visual Inspection Findings |
| --- | --- | --- |
| English — Dark | `docs/carbonos-v3/phase-04b/screenshots/copilot-en-dark.png` | Crisp obsidian-forest contrast; `READ-ONLY ADVISORY` badge, amber `PARTIAL_OFFICIAL_IPCC_ONLY (2/6)` corpus banner listing all 4 missing PDFs, grounded claims with `[C1]`/`[C2]` chips, `retrieve_source_passages (ok)` tool trace, and `Tenant Private` source badges all clearly legible with zero clipping. |
| English — Light | `docs/carbonos-v3/phase-04b/screenshots/copilot-en-light.png` | Editorial ivory palette verified. An initial visual inspection spotted low contrast on the selected Recent Answers card (`bg-emerald/10`); updated to `border-emerald-500/60 bg-emerald-500/10 text-fg-primary` + `text-fg-secondary` (rendering crisp white text on solid emerald active button), recaptured, and re-verified clean. |
| Bangla — Dark | `docs/carbonos-v3/phase-04b/screenshots/copilot-bn-dark.png` | Full Bangla typography (`Noto Sans Bengali`) rendered cleanly: `ক্লাইমেট কোপাইলট`, `শুধু-পঠনযোগ্য পরামর্শমূলক`, `সক্রিয় কর্পাস ও প্রস্তুতি: PARTIAL_OFFICIAL_IPCC_ONLY`, `প্রমাণভিত্তিক বক্তব্য`, `শুধু-পঠনযোগ্য টুল ব্যবহৃত`, `প্রতিষ্ঠানের নিজস্ব নথি` — zero text overflow or broken glyphs. |
| Bangla — Light | `docs/carbonos-v3/phase-04b/screenshots/copilot-bn-light.png` | Clean light-mode contrast across all Bangla headings, amber corpus banner, active answer card, `[C1]`/`[C2]` jump buttons, and citation cards. |

---

## 3. Accessibility & Responsive Verification

- **Automated `axe-core` (WCAG 2.0/2.1/2.2 A + AA):**
  - Local verification via `scripts/audit_phase02_axe.mjs` on `/platform/esg?section=copilot`:
    - English (`dark` + `light`): **`0` violations (`violations: none`)**
    - Bangla (`dark` + `light`): **`0` violations (`violations: none`)**
  - Full 36-audit remote CI matrix (`phase03-qa`) documented in Doc 14.
- **Responsive Viewport Verification (`phase04b-copilot-rag.spec.ts`):**
  - `desktop-chromium` (`1440×900`): **PASS** (`10.7s`)
  - `tablet-chromium` (`1024×900`): **PASS** (`2.9s`)
  - `mobile-chromium` (`Pixel 5`): **PASS** (`2.5s`)
- **Design-System & Contrast Guards:**
  - `npm run check:colors` **PASS**; `npm run check:contrast` **PASS** (all 74 WCAG AA token pairs `>= 4.5:1`); `python -m orchestrator.cli frontend-check --area all` **ALL `[OK]`**.
- **Explicit Testing Boundaries Preserved:**
  - Automated Playwright WebKit is **not** physical macOS/iOS Safari, and `axe-core` is **not** a substitute for manual NVDA/VoiceOver/JAWS screen-reader testing or real-user field performance (RUM). Those remain explicitly open pending dedicated manual QA.
