# 16. Hand-over to P04

**P04 has not been started.**

## What P04 can build on

| Need | Use |
|---|---|
| A page or panel | The components in [02](02_DESIGN_SYSTEM_AND_BRAND.md), live at `/dev/design-system` in a development build |
| A chart | ChartFrame and the three charts in [06](06_VISUALIZATION_SYSTEM.md) |
| A text | `src/content/ui/en.js` and `bn.js`, with the words of the [glossary](GLOSSARY_EN_BN.md) |
| A new section | One entry in `src/config/workspaceSections.js`, one panel, one title. The tests name what is missing |
| Answers with sources | The Copilot page has the frame, the states and the citation list. P04 brings the content |

## Rules to keep

1. No calculation in the browser. A new sum comes from the service.
2. No record, not known and not loaded are three different things, and none of them is zero.
3. Synthetic data stays marked, in charts, exports and presentation mode.
4. No "certified", "verified" or "approved" without a named body behind it. Run `npm run check:claims`.
5. Status of a capability only in `inference/capabilities.json`.
6. A new route with an identifier goes into `test_esg_cross_tenant_sweep`. It caught one in this phase.
7. Every page in both languages, both themes and seven widths: `all-routes.spec.ts` does it once the address is in its list.
8. A test of a fast click uses a position on the screen. Playwright's own click hides covered buttons.
9. Text that arrives later keeps its place from the start. The page must not move.
10. No `router.refresh()` without an action of the visitor. If somebody leaves meanwhile, Next.js reopens the old page ([08](08_BILINGUAL_AND_WEBKIT_FIX.md)).

## Needed from the service

| Field | For | Suggested phase |
|---|---|---|
| Production quantity or turnover for a period, with source and approval | Intensity | P05 or P06 |
| Difference between two periods, with the reason if methods differ | "What changed" as a figure | P05 |
| Codes for the remaining refusals | Bangla messages without an English part | P04 |

## Known limits

See the list in the [acceptance report](15_P03_ACCEPTANCE_REPORT.md).

## Before P04 starts

| Need | From |
|---|---|
| Decision on the verdict of P03 | Owner |
| The five open P01 actions, the exposed keys first | Owner, account holders, reviewers |
| Fluent Bangla review | Reviewer |
| Official documents that the Copilot may cite, with permission to store them. Two of the six planned are present | Owner |
