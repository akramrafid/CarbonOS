# 09. Demonstration rehearsal record

## Result

**Ten rehearsals passed in a row on commit `d622b27`. Five of them ran without a network.** The presenter was a script that drives a real browser, not a person. A person must still rehearse on the projector.

| # | Start (UTC) | Commit | Fixture | Plan | Language, theme | Presenter | Duration | Errors | Pass |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2026-12-23 02:18 | `d622b27` | `53e836042f39` | B, no network | English, light | Automated browser | 12.1 s | 0 | Yes |
| 2 | 2026-12-23 02:18 | `d622b27` | `53e836042f39` | B, no network | English, light | Automated browser | 10.3 s | 0 | Yes |
| 3 | 2026-12-23 02:18 | `d622b27` | `53e836042f39` | B, no network | English, light | Automated browser | 10.1 s | 0 | Yes |
| 4 | 2026-12-23 02:18 | `d622b27` | `53e836042f39` | B, no network | Bangla, dark | Automated browser | 10.6 s | 0 | Yes |
| 5 | 2026-12-23 02:18 | `d622b27` | `53e836042f39` | B, no network | Bangla, dark | Automated browser | 10.7 s | 0 | Yes |
| 6 | 2026-12-23 02:19 | `d622b27` | `53e836042f39` | B, network on | English, dark | Automated browser | 10.2 s | 0 | Yes |
| 7 | 2026-12-23 02:19 | `d622b27` | `53e836042f39` | B, network on | English, dark | Automated browser | 9.9 s | 0 | Yes |
| 8 | 2026-12-23 02:19 | `d622b27` | `53e836042f39` | B, network on | English, dark | Automated browser | 10.3 s | 0 | Yes |
| 9 | 2026-12-23 02:19 | `d622b27` | `53e836042f39` | B, network on | Bangla, light | Automated browser | 10.8 s | 0 | Yes |
| 10 | 2026-12-23 02:19 | `d622b27` | `53e836042f39` | B, network on | Bangla, light | Automated browser | 10.7 s | 0 | Yes |

"Fixture" is the checksum of the expected totals. The dataset's own checksum is `d7128de095a2…`. Each file in [`evidence/rehearsals/`](evidence/rehearsals/) holds the time of every step.

Each rehearsal starts from a clean browser and does the whole path: home page, pilot page, workspace, sample bill, checking values, sending, trying to approve one's own record, approval by a second person, calculation, report, evidence, project file, proposal and reset. An error in the browser console or a wrong total makes the run fail. In the runs without a network, so does any request to an address outside the laptop.

**In CI, on the same commit:** five runs without a network in each of Chromium, Firefox and WebKit, 15 in all, passed ([run 51226239881](https://github.com/akramrafid/CarbonOS/actions/runs/51226239881)).

## The count was reset twice

An error sets the count back to zero. That happened twice in the last days, and both errors were real:

| Commit | What failed | Cause | Fix |
|---|---|---|---|
| `143d058` | In CI, the second Chromium run showed a 403 error during the reset | The reset first deleted the workspace and then built it again. A page that read in between was refused | `a7261de`: the reset is one step in the database. If it fails, the old workspace stays |
| `a7261de` | On the laptop, the third run found the pilot page blank | The server sent a blank placeholder first and swapped the page in by script. An update before the swap brought the placeholder back | `d622b27`: every page arrives complete, and a test checks it on every route |

Ten runs had already passed on `143d058`. They do not count, because the code changed afterwards.

One more error showed up while preparing: stopping the offline demonstration left its web server running, so the next start was refused. `143d058` fixes it.

## Presentation tests from the P00 plan

| ID | Test | Result | Where |
|---|---|---|---|
| D-01 | Total visible in 5 s or less | **PASS**, 1.4 to 2.4 s on the laptop | `rehearse.mjs` |
| D-02 | Overview equals the separate totals | **PASS** | `rehearse.mjs`, `test_esg_demo_fixture` |
| D-03 | A missing month is shown as missing | **PASS** | same |
| D-04 | Values, unit, period and place on the Bangla bill | **PASS** | same |
| D-05 | A contributor cannot approve their own record | **PASS** | `rehearse.mjs` |
| D-06 | Total after approval equals the expected value | **PASS** | `rehearse.mjs` |
| D-07 | Evidence shows bill, factor, approver and version | **PASS** | `rehearse.mjs` |
| D-08 to D-12 | Copilot, planner and satellite steps | **NOT EVALUATED**: later phases | – |
| D-13 | "Awaiting independent verifier", no serial number | **PASS** | `rehearse.mjs` |
| D-14 | Deployment page is a proposal | **PASS** | `rehearse.mjs` |
| D-15 | Reset in 10 s or less | **PASS**, 1.4 s | `rehearse.mjs` |

## Failure tests

| ID | Failure | Result | Where |
|---|---|---|---|
| F-01 | No network for the whole path | **PASS** | Runs 1 to 5, and CI |
| F-02 | The service stops while a bill is checked | **PASS**: message within 2 s, no invented value, retry works | `esg-demo-failures.spec.ts` |
| F-03 | Answers after 10 s | **PASS**: page usable, one submission | same |
| F-04 | Slow mobile network, first figures in 8 s | **PASS** at 5.0 s. The 2% packet loss is **NOT EVALUATED**: the browser cannot simulate it | same |
| F-05 | The session ends during the demonstration | **PASS**: one click, same workspace | `esg-demo-session.spec.ts` |
| F-06 | Reload at each step | **PASS** | `esg-demo-failures.spec.ts` |
| F-07 | The Copilot's provider is unavailable | Outside the P01 path. Existing Copilot tests pass | `phase04b-copilot-rag.spec.ts` |
| F-08 | The service is down from the start | **PASS**: an error, no demonstration figures | `esg-demo-failures.spec.ts` |

## Access and language tests

| ID | Test | Result |
|---|---|---|
| A-01 | axe on each screen, two themes, two languages, three widths | **PASS** |
| A-02 | The path by keyboard only | **PASS** in both languages, at laptop and tablet size |
| A-03 | VoiceOver and NVDA used by a person | **BLOCKED**: needs people |
| A-04 | 320 px width, equal to 400% zoom | **PASS** |
| A-05 | Reduced motion | **PASS** on the public pages; the workspace was not tested separately |
| A-06 | Bangla approved by a fluent reader | **BLOCKED**: needs a person |
| A-07 | Screenshot comparison at six widths | **NOT EVALUATED**: no earlier approved pictures exist to compare with |

## Not rehearsed

- **Plan A, hosted.** Nothing is deployed.
- **A real projector, a real phone and a person presenting.** The checklist is in [07](07_OFFLINE_AND_HOSTED_DEMO_ARCHITECTURE.md).

## Recordings (Plan C)

One recording for each language was made without a network on `d622b27`, about 30 seconds each. They are on the engineering laptop in `.demo-offline/recordings/` and not in the repository. Each frame says that the company and data are fictional.
