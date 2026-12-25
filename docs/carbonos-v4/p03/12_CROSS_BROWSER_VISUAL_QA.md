# 12. Browsers and visual review

## Browsers

| Browser | Where | Result |
|---|---|---|
| Chromium 141 | Laptop and CI, three screen sizes | **PASS.** Desktop 237, tablet 227, phone 227 tests. None needed a second try |
| Firefox | CI only; it does not start on the laptop | **PASS**, together with WebKit 130 tests, 11 skipped |
| WebKit (Playwright), desktop and phone size | Laptop and CI | **PASS**, see Firefox |
| Safari, iPhone, Android | – | **NOT EVALUATED**: no devices |

**A crash that is not ours.** WebKit 26.0 of Playwright stops on the second page load after a page has changed its address with `history.pushState` and was reloaded. A plain HTML page with one such call and no line of CarbonOS crashes in 3 of 3 attempts, whether it is reloaded or another address is opened. The crash report names `WebCore::Navigation::initializeForNewWindow`. The test of the presentation mode therefore leaves out its last reload in WebKit and checks there that nothing of the presentation is stored any more. Whether the Safari that people use is affected: **NOT EVALUATED**.

## Widths

320, 390, 720 (200 % zoom), 768, 1,440, 1,920 and 2,560 px. All 38 addresses in both languages: no page is wider than the screen and no text is cut off. The sections with the longest tables were also tested with names of 120 letters and totals of twelve digits: `p03-long-content.spec.ts`.

## Pictures

| Set | Content |
|---|---|
| [screens/compare](evidence/screens/compare) | Before and after, side by side, same page, width, language and theme |
| [screens/before](evidence/screens/before) | Eight main pages in P02 |
| [screens/after](evidence/screens/after) | Wide screens, tablet, and Bangla in the dark theme |
| [screens/states](evidence/screens/states) | Loading, failure, offline, no right, nothing found, dialogs, drawer |

The company, the figures and the bills in them are fictional. The states were made by holding back or refusing requests in the browser; no figure was added.

## Height of a page, before and after

| Page | Desktop before | Desktop now | Phone before | Phone now |
|---|---|---|---|---|
| Homepage | 11,055 | 6,691 | 18,900 | 11,282 |
| Command Center | 2,613 | 2,603 | 4,439 | 5,394 |
| Ledger | 3,880 | 1,814 | 6,211 | 7,798 |
| Emission factors | 2,141 | 1,024 | 3,812 | 1,821 |
| Reporting periods | 2,372 | 2,846 | 4,023 | 5,284 |
| Compliance | 3,246 | 1,868 | 5,703 | 4,762 |
| Supply chain | 2,314 | 1,673 | 4,167 | 3,885 |
| Metrics | 977 | 900 | 1,679 | 1,316 |
| Copilot | 2,142 | 1,786 | 3,137 | 2,545 |
| Audit trail | 16,024 | 3,422 | 16,264 | 9,238 |

In pixels, at 1,440 and 390 px width, in English.

**Three pages are longer on a phone than before:** Command Center, ledger and reporting periods. The Command Center now also shows uncertainty, the 15 Scope 3 categories, each facility by scope and the latest activity. Reporting periods got the six steps to a locked report. In the ledger each record is a block with names beside its values; before, the table was cut off and had to be pushed sideways.

## Findings of the review, all fixed

| Finding | Commit |
|---|---|
| Bangla headlines touched each other in two lines | `3f4ed85` |
| A status word pushed the homepage beyond 320 px | `6742540` |
| Names of factors broke after each hyphen in a narrow column | `3f4ed85` |
| Offline page also said "No reporting period yet" | `3db3cca` |
| Error box touched the panel below | `3db3cca` |
| "admin" in quotation marks instead of the name of the right | `3db3cca` |
| Rail, atlas status and range sentence moved the page while opening | `8517492` |
| Last column of the ledger touched its frame at 1,440 px and was cut at 1,366 px | `f078ee9` |
| Bangla word for Scope 3 categories differed between pages | `6742540` |

Found by CI on Linux and not on the laptop:

| Finding | Commit |
|---|---|
| Bangla workspace moved by 0.23 when the font arrived | `8088350` |
| Order of units in the ledger differs between SQLite and PostgreSQL. Both are right; the test expected one of them | `80f2975` |
| Footer of the page for unknown addresses drawn before the content, once in a tablet run | `242029b` |
| Steps of a reporting period moved the page on a tablet | `8dd2dcf` |
| A link followed right after a language change led back to the old page (WebKit, Firefox) | `eec309f` |

## Who reviewed

**One agent wrote the pages, took the pictures and looked at them.** That finds faults, but it is not an independent design review. A person has to judge whether the design is good enough for the meeting. This is condition 2 of the [acceptance report](15_P03_ACCEPTANCE_REPORT.md).

There is no automatic comparison of pictures in CI. The new pictures can become its baseline once a person has accepted the design.
