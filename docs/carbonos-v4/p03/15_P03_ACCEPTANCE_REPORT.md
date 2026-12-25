# 15. P03 acceptance report

## Verdict: **CONDITIONAL PASS**

The interface is rebuilt, tested and faster. All six slow sections meet the target of 2.5 s. No wrong figure, lost warning or broken main path is known. The pass is conditional, because these need people or devices that were not available:

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | A fluent reader checks the Bangla texts. P03 wrote or changed most of them | Reviewer | In use, marked here as unreviewed |
| 2 | A person looks at the design and accepts it | Owner, ideally with a designer | All visual review was done by the same agent that wrote the pages. **This is not an independent approval** |
| 3 | Test with a real screen reader, a real iPhone and a real Android phone | A tester | **NOT EVALUATED** |
| 4 | One rehearsal by a person on the real projector | Presenter | Rehearsed by script only |

**This verdict is for P03 only. P01 remains BLOCKED** on its owner actions, and the conditions of P02 stay open. Both lists are below. P03 is built on both and cannot be released before them.

Only the owner can give the final acceptance. **A finished P03 does not authorise a production deployment.**

## Mandatory hand-over items

| Item | Result | Evidence |
|---|---|---|
| A. Six slow sections | **Closed.** Largest content on a phone 1.1–1.7 s instead of 4.1–4.5 s; first real figure 2.7–3.2 s instead of 4.2–4.9 s | [10](10_PERFORMANCE_OPTIMIZATION.md) |
| B. English in Bangla mode | **Closed**, except for the review by a person | [08](08_BILINGUAL_AND_WEBKIT_FIX.md) |
| C. Language lost after a theme change | **Closed.** Cause proven, fixed, ten tests without a second try | [08](08_BILINGUAL_AND_WEBKIT_FIX.md) |
| D. Effect of an applied base-year change | **Closed** | [05](05_ACCOUNTING_WORKSPACE.md) |

## The gate from the P03 specification

| Condition | Result | Evidence |
|---|---|---|
| No authoritative figure is calculated in the browser | Met | [04](04_COMMAND_CENTER_REDESIGN.md) |
| No regression of P01 and P02 | Met | [14](14_FULL_REGRESSION_AND_CI.md) |
| Unknown is never zero | Met. One violation from before P03, in the Climate Atlas, was found and fixed | [01](01_BASELINE_VISUAL_AUDIT.md) |
| Synthetic data stays labelled | Met, also in presentation mode and in charts | [13](13_EXECUTIVE_DEMO_EXPERIENCE.md) |
| No critical page broken | Met: every page in two languages and two themes | [12](12_CROSS_BROWSER_VISUAL_QA.md) |
| No major accessibility fault | None found by automated tests. **No screen reader was used** | [11](11_ACCESSIBILITY_AUDIT.md) |
| Bangla survives changes and reloads | Met | [08](08_BILINGUAL_AND_WEBKIT_FIX.md) |
| The demonstration works | Met: 10 of 10 on the laptop without a network, 15 of 15 in CI | [13](13_EXECUTIVE_DEMO_EXPERIENCE.md) |
| Performance | Met | [10](10_PERFORMANCE_OPTIMIZATION.md) |
| No serious layout fault | None known: seven widths, both languages | [12](12_CROSS_BROWSER_VISUAL_QA.md) |
| CI green on the exact commit | Met on `85f29c1`: all three workflows, twice. One test needed a second try in one of the two runs; its cause is found and fixed | [14](14_FULL_REGRESSION_AND_CI.md) |

## The twelve criteria for a premium interface

| # | Criterion | State |
|---|---|---|
| 1 | Clear order of importance | Met: one total, one primary button in a view |
| 2 | Own identity | Met in our judgement; condition 2 |
| 3 | Consistent type and spacing | Met: one set of tokens, kept by tests |
| 4 | No surplus of cards, lines and colours | Met: lines and space instead of boxes |
| 5 | Credible content | Met: `check:claims` finds nothing unsupported |
| 6 | Responsive and accessible | Met in automated tests; condition 3 |
| 7 | Good states for loading, empty, failure, offline, no right | Met, with pictures |
| 8 | Two languages of equal quality | Complete; quality is condition 1 |
| 9 | Honest charts | Met |
| 10 | No broken workflow | Met |
| 11 | Performance within the budget | Met |
| 12 | Pictures and tests as evidence | Met |

## Defects and commits

| Defect | Commit | Test |
|---|---|---|
| Click after a theme change lost (P02 F-06) | `905458a` | `p03-language.spec.ts` |
| Link after a language change led back to the old page. Made and found in P03 | `eec309f` | `p03-language.spec.ts` |
| Page drawn twice in WebKit because of digits | `c566ff7` | same, `uiTexts.test.mjs` |
| Activity filter without effect; search only on the page shown | `3c864f9` | `test_esg_ledger` |
| Atlas drew missing cells as 0 | `12d88b8` | `atlasShapes.test.mjs`, `phase03-atlas.spec.ts` |
| Failed request looked like "not calculated" | `878378f` | `esg-demo-failures.spec.ts` |
| Service gone looked like "nothing set up" | `3db3cca` | same, F-09 |
| Applied base-year change showed "—" | `5876c21` | `baseYearModel.test.mjs`, `p02-accounting.spec.ts` |
| Disclosure gaps only in English | `6f4df43`, `7d0f7ae` | `test_esg_disclosures`, `uiTexts.test.mjs` |
| Browser messages in the language of the computer | `81ca61e` | `p03-language.spec.ts`, own check |
| New address answered 200 for another organisation's period. It held no data. Made and found in P03 | `bae42c0` | `test_esg_cross_tenant_sweep` |
| Page moved while it opened, on phone and tablet | `202c6d9`, `3db3cca`, `8517492`, `8088350`, `8dd2dcf`, `242029b` | `all-routes.spec.ts` |

## Known limits

- **No intensity chart.** The service has no production quantities. See [06](06_VISUALIZATION_SYSTEM.md).
- **No difference between periods as a figure.** Both periods are shown side by side.
- **Real satellite answers were not tested**; the credentials are not present.
- The homepage uses 10 to 11 type sizes instead of eight.
- The logo artwork reads "CarbonZero", the product is CarbonOS. The owner decides.
- Refusals that the service explains in its own words are English inside a Bangla sentence.
- On SQLite, many new demonstrations at the same moment wait for each other. The server version uses PostgreSQL.
- On a slow phone the first real figure needs about three seconds, and the atlas map keeps the processor busy for two seconds.
- On a slow connection the first Bangla page may show the Bangla letters of the device instead of our font.
- All tests were written by the author of the changes.

## Open from P01

| # | Action | Who |
|---|---|---|
| 1 | **Replace the exposed OpenWeather and Blynk keys.** They are still in the public history | Holder of the accounts |
| 2 | Protect `main`; turn on secret scanning and push protection | Repository administrator |
| 3 | Approve cost and address of the hosted demonstration | Owner |
| 4 | Fluent Bangla review, and a test with VoiceOver or NVDA by a person | Reviewers |
| 5 | A second person calculates the four expected totals | Anyone with a spreadsheet |

## Open from P02

| # | Condition | Who |
|---|---|---|
| 1 | A person outside the project checks the method | Independent carbon accountant or verifier |
| 2 | An approved Bangladesh grid factor with its document (B-05). Until then, real reports for Bangladesh stay blocked | Owner, from the responsible authority |
| 3 | Fluent review of the P02 texts | Reviewer |
| 4 | Database roles and containers on a real server | Whoever runs the server |

## Order of merging

PR 10, 11, 12, then the P03 pull request, and only when the owner decides. **Nothing was merged or deployed.**
