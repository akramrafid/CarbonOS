# 08. Front end and accessibility

P01 repaired the demonstration path and every public page. **It is not the full redesign.** That is P03.

## What changed on the demonstration path

| Screen | Before | Now |
|---|---|---|
| Add a bill | Five steps; could not post a normal PDF bill | Three steps. The page image is beside the values, and each value is marked on it |
| Overview | Several banners, one total | One banner; total, scope shares, month-by-month coverage with missing months marked, readiness |
| Ledger | Identical "open record" links | Each link names the factory, activity and date |
| Report | A table of calculation lines | A readable report. Each line opens its record, bill, factor and approvers |
| Pilot page | None | Three sourced facts, an example project file that waits for a verifier, and the proposal |

Every figure on this path has a value, unit, period and source. It also shows an uncertainty or says that none is known.

## Checks on every route

[`tests/e2e/all-routes.spec.ts`](../../../tests/e2e/all-routes.spec.ts) opens 39 addresses in English and Bangla, light and dark, at three widths: 468 page views. On each it checks:

| Check | Result |
|---|---|
| WCAG 2.2 A and AA rules that axe can test | No violation |
| Page language set by the server | Right on all |
| Console and hydration errors | None |
| Wider than the screen | Never; also checked at 320 px, equal to 400% zoom |
| Layout shift | 0.1 or less on all |
| Page sent complete by the server, not as a placeholder | Yes on all |

## Problems found and fixed

| Problem | P00 | Fix |
|---|---|---|
| The language returned to English on each reload, on all 32 routes | H-15 | The choice is a cookie, and the server renders in that language |
| Fields without labels; text with too little contrast | H-16 | Labels and colour tokens |
| Hydration errors on four routes | M-16 | Those pages were rebuilt or taken down |
| Layout shift of 0.381 | M-17 | Page taken down. Space is reserved on the rest |
| Scope 2 drawn in the colour of Scope 1 | M-18 | Three separate colours, checked for colour blindness |
| Status colours used 45 times and defined nowhere | new | Defined |
| The theme changed after the first paint, and the page jumped sideways | new | The script now runs before the first paint |
| Tables could not be scrolled by keyboard | new | Tables take focus |
| About 25 screen-reader labels were English on Bangla pages | new | Translated |
| The report page said "no calculation yet" while it was loading, or when loading failed | new | Says which |
| While the overview loaded, or when one request failed, it showed a smaller sum as the gross inventory, for example Scope 3 alone at 100% | new | No total appears until every part has been read. If a part fails, the page says "Total not shown" |
| After a change of period, counts of the last period stayed for a moment | new | Cleared at once |
| Opening the Copilot page stopped the accounting service for 6 seconds, because it loaded a language model | new | The page no longer loads it |
| A reload lost the period, factory and step | new | Kept in the address |
| The server sent a blank placeholder first and swapped the page in by script. Rarely, the page stayed blank | new | Every page arrives complete. The test on all routes fails if a placeholder comes back |
| Frames on the bill covered the characters, and the page image could stay blank | new | Space around the characters; "loading" until the image can be drawn |

## Keyboard

`tests/e2e/demo-keyboard.spec.ts` completes the path from the sample bill to the report with the keyboard only, in both languages, at laptop and tablet size. It also checks that focus is visible on each control it uses.

## Screens

| | |
|---|---|
| ![Overview in English, light](evidence/screens/03-workspace-en-light.jpg) | ![Checking bill values in Bangla, dark](evidence/screens/04-upload-bn-dark.jpg) |
| Overview | Checking the values of a Bangla bill |
| ![Report in English, light](evidence/screens/10-report-en-light.jpg) | ![Evidence in Bangla, dark](evidence/screens/11-evidence-bn-dark.jpg) |
| Report | The evidence behind one line |

## Still open

- **A fluent reader must approve the Bangla.** All demonstration texts exist in Bangla and their keys match the English ones. No fluent person has reviewed them.
- **VoiceOver and NVDA** have not been used by a person. axe finds only part of all accessibility problems.
- Outside the demonstration path, these panels are English only: Organisation, Bill analysis, Compliance, Scope 3, Metrics, People and the evidence assistant.
- The logo says CarbonZero and the text says CarbonOS. The owner must choose (B-10).
- **Six workspace sections need 4.2 to 4.4 s on a slow phone profile** before their largest text appears; the target is 2.5 s. See [10](10_PERFORMANCE_REPORT.md).
- The visual redesign, shared components and new home page are P03.
