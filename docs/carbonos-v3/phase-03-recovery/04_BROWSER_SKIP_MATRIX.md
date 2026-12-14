# 04 — Browser skip audit and cross-browser results (Phase 03-R, item E)

## The 35 baseline skips (esg-ci, Phase 03 head `744ec84`), and the 25 above Phase 02's 10

All skips are runtime `test.skip(condition, reason)` in four specs. The 35 come from 3 sources, not 25 new
requirements:

| # | Spec / test | Projects skipped | Reason | Alternative coverage | New in Phase 03? | Required? | Disposition |
| ---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 10 | `phase02-marketing.spec.ts`: 5 `desktopOnly` tests (viewport loops, audits) | tablet-chromium, mobile-chromium | Each test loops over all seven viewports itself | The same test on desktop-chromium covers every viewport | No (Phase 02 baseline) | Yes, covered | **Kept**: running it per project only repeats the loop |
| 22 | `phase03-atlas.spec.ts`: 11 Atlas contract tests | tablet-chromium, mobile-chromium | "contract behaviour; layouts are covered by the visual QA run" | Unit contract tests; visual QA | Yes | Yes: the mobile Atlas flow is a required workflow | **Restored**: 22/22 pass at tablet and phone widths (local, production build); skip removed in `fff7c01` |
| 1 | `phase03-workspace.spec.ts`: "each section has its own URL and the sidebar marks the current one" | mobile-chromium | The sidebar is a drawer on phones | "the mobile drawer offers the same sections" (mobile) | Yes | Yes, covered | **Kept**: complementary layouts |
| 2 | `phase03-workspace.spec.ts`: "the mobile drawer offers the same sections and the app switcher" | desktop-chromium, tablet-chromium | Phone layout only | The sidebar test (desktop/tablet) | Yes | Yes, covered | **Kept**: complementary layouts |

**After Phase 03-R: 13 skips** (10 + 1 + 2), each with a running counterpart that exercises the same requirement in
the other layout or inside its viewport loop. No security, accounting, tenant-isolation or required-workflow assertion
is skipped or removed. The Atlas tests' assertions are unchanged; only the project filter was lifted.

## Cross-browser subset (`QA_CROSS_BROWSER=1`, phase03-qa)

- **Projects:** desktop-firefox, desktop-webkit and mobile-webkit run `phase03-workspace`, `phase01a-smoke`,
  `esg-demo-session` and, new, `phase03r-evidence-preview`.
- **Skips:** 3, the same complementary layout pair as above.
- **Firefox download step:** NOT EVALUATED (see `01_EVIDENCE_PREVIEW_SECURITY.md`). It is recorded as a test
  annotation, not a skip.
- **WebKit is not Safari.** Actual Safari and real screen-reader testing were **NOT EVALUATED**: neither is available
  in this environment.
- Final counts are in `00_RECOVERY_SUMMARY.md`.

## QA execution time

| Step (phase03-qa run `49099477125`, `744ec84`) | Minutes |
| :--- | ---: |
| After screenshots (182) | 4 |
| Lighthouse (3 runs × 6 routes × 2 profiles) | 8 |
| **Before screenshots from Phase 02 `87de42d`** | **53** |
| Firefox / WebKit subset | 1 |

- **Cause:** the readiness wait looked for Phase 03's `[data-workspace-section]`, which the Phase 02 build never
  renders. All 98 baseline workspace captures waited the full 30 s and were written to the manifest as
  `ready: false`, although the page had rendered (checked visually, e.g. `before/platform-esg-390x844-light.png`).
- **Fix (`fff7c01`):** readiness also accepts the baseline's own `nav[aria-label="ESG workspace sections"]`, which no
  longer exists in current builds. The job timeout went from 120 to 60 minutes.
- **Why there is no cache:** the baseline is still regenerated on every run. Its provenance depends on the current
  capture script, browser and API fixtures, so reusing cached images would need a key covering all of them.
- **Provenance:** screenshot manifests now record `commit` (full SHA; the baseline step resolves `87de42d`),
  `browser` version, `language`, `themes` and `viewports`. Earlier manifests recorded only per-capture
  viewport/theme/language.

## Visual inspection (representative)

- **Phone workspace, `390x844`, light theme:**
  - The Phase 02 baseline shows the old tabbed workspace. Phase 03 shows the Command Center with the demo notice.
    There is no clipping or overlap, and the numbers are readable.
- **Bangla capture (`after-bn/platform-esg-390x844-light-bn.png`):**
  - Headings, the demo notice, persona controls and the bottom navigation render in Bangla.
  - The header's **"Sign out" was still English**; fixed in `5fb3dc1` with the existing `workspace.settings.signOut`
    key.
  - Organisation, period and user names are data and stay as entered.
