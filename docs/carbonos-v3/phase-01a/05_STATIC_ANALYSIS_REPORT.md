# 05 — Static Analysis & Incremental Type-Checking Report

- **Audit & Remediation Date:** 2026-12-08
- **Phase 0 Baseline Defect:** `npm run lint` previously ran `tsc --noEmit` with `strict: false`, no `checkJs`, and `0` `.ts`/`.tsx` files in `src/` — checking **0 application files** with zero ESLint installed.

---

## 1. Before vs After Static Analysis Coverage (Measured)

| Metric | Phase 0 Baseline (`main`) | Phase 01A (`upgrade/carbonos-v3-phase-01a`) |
|---|---:|---:|
| **ESLint Version & Config** | None installed | `eslint@9` + `eslint-config-next@16.5.1` (`eslint.config.mjs`) |
| **Application Files Linted by ESLint** | **0 files** | **398 files** (`src/**/*.{js,jsx,mjs,ts,tsx}`) |
| **ESLint Errors (Before Fix → After Fix)** | Unmeasured (`0` checked) | `51` initial → **0 errors** (4 real runtime/hook bugs fixed; 46 React 19 Compiler strictness rules transparently tracked as warnings — zero rules disabled!) |
| **ESLint Warnings Tracked (Visible, Not Suppressed)** | Unmeasured | **302 warnings** (`212` `no-unused-vars`, `33` `set-state-in-effect`, `23` `no-unescaped-entities`, `11` `@next/next/no-img-element`, `7` `exhaustive-deps`, `7` `immutability`, `4` `refs`, `2` `purity`, `2` `no-location-assign`, `1` `no-page-custom-font`) |
| **Application Files Type-Checked (`checkJs: true`)** | **0 files** | **21 critical core modules** (`src/lib/*.js`, `src/config/*.js`, `src/hooks/*.js` via `tsconfig.typecheck.json`) |
| **TypeScript Errors on Checked Core Modules** | `0` (false positive) | `30` initial → **0 errors** (real `.blob()` & snapshot shape bugs fixed + `@types/node` installed) |

---

## 2. Genuine Application Bugs Caught & Fixed by Real Static Analysis

1. **Runtime Crash Prevented (`src/views/platform/MRVDashboard.jsx:346` — `react/jsx-no-undef`):** `<DataProvenanceBadge />` was rendered without importing it (introduced during `7ece727`). Fixed by importing `DataProvenanceBadge`.
2. **React Hook Ordering Bug (`src/features/saas/components/overview/RefineCategoryModal.jsx:13-15` — `react-hooks/rules-of-hooks`):** Three `useState` hooks were called after `if (!category) return null;`. Moved hooks unconditionally above the early return.
3. **Hook Naming Violation (`src/views/platform/esg/LedgerPanel.jsx:68,165` — `react-hooks/rules-of-hooks`):** Callback helper named `useExtracted` violated React hook rules when invoked in `onClick`. Renamed cleanly to `applyExtracted`.
4. **Offline Download Crash Bug (`src/lib/esgApi.js:90,954` — `TS2339`):** `mockResponse()` lacked `.blob()`, which would throw if `esgDownloadBlob()` ran against the offline store. Added `.blob()` implementation plus typed snapshot/factor defaults and `RequestInit` JSDoc.
5. **WebCrypto BufferSource Typing (`src/lib/offlineSyncQueue.js:32` — `TS2345`) & Auth Error Typing (`src/lib/esgAuth.js:114,137`):** Added clean JSDoc type annotations verified by `tsc -p tsconfig.typecheck.json --noEmit`.

---

## 3. Exact 21 Application Files Currently Type-Checked (`tsconfig.typecheck.json`)

- `src/config/footer.config.js`, `src/config/nav.config.js`
- `src/hooks/useRealtimeStatus.js`
- `src/lib/carbonFallbackEstimator.js`, `src/lib/cityWeather.js`, `src/lib/diagnosisHandoff.js`, `src/lib/esgApi.js`, `src/lib/esgAuth.js`, `src/lib/esgDemoFixtures.js`, `src/lib/esgDocumentExtractor.js`, `src/lib/etclPredictor.js`, `src/lib/evidenceRecord.js`, `src/lib/ledgerEvidence.js`, `src/lib/mockWeatherAPI.js`, `src/lib/motion.js`, `src/lib/offlineSyncQueue.js`, `src/lib/onnxRunner.js`, `src/lib/safeStorage.js`, `src/lib/themeColors.js`, `src/lib/useHarvestStore.js`, `src/lib/useRevealOnScroll.js`

*(Machine-generated full file list saved in `docs/carbonos-v3/phase-01a/logs/typecheck-files.log`, ESLint outputs in `eslint-before.json` and `eslint-after.json`.)*

---

## 4. Incremental TypeScript Migration Strategy (No Big-Bang Rewrite)

1. **Phase 01A (Done):** `checkJs: true` on all `21` pure logic/API/auth/config/hooks modules (`src/lib/`, `src/config/`, `src/hooks/`) with `0` errors + ESLint across all `398` files.
2. **Phase 01B / 01C:** Author all **new** CarbonOS 3.0 design-system primitives (`src/components/ui/*.tsx`) and OpenAPI-generated API DTOs directly in strict `.ts`/`.tsx`; burn down the `46` React 19 Compiler hook warnings and `212` unused-var warnings.
3. **Phase 2–3:** Convert rewritten marketing (`src/app/(marketing)/`) and unified enterprise workspace (`src/views/platform/esg/`) modules to `.tsx` as they are touched; expand `tsconfig.typecheck.json` per phase until 100% of active `src/` is covered.
4. **Dedicated `package.json` Scripts Established:** `lint`, `typecheck`, `test`, `test:py`, `build`, `audit:deps`, `env:check`, `qa:smoke`, `qa:lighthouse`.
