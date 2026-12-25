# 13. The Studio

`/platform/esg?section=decarbonization`, in the group "Intelligence & planning", marked **Experimental**. It uses the components, colours and type of P03. No new package.

## One screen

| Pane | Shows |
|---|---|
| Left: measures and limits | Measures by plant with a tick, goal, budget, target |
| Middle: the plan | "12 of 19 measures", change by the target year in large type, investment, present value, payback, rate of return, tonnes; the budget curve with its slider; five views |
| Right: what it rests on | Base year with status and uncertainty, what kind of figure this is, class of every assumption, limits of the model, hash |

| View | Shows |
|---|---|
| Measures | What is in the plan, and **why each other measure is not** |
| Cost curve | Alone and in the plan, interactions, the warning about ranking |
| Year by year | Emissions by scope against the reference, energy, cash |
| What if | 21 cases, how often each measure is among the best, a plan that breaks less |
| Versions | Save, open, compare, check again, review, document, exports |

From 1280 pixels the panes stand side by side. Below that, four steps lead through them: Measures, Limits, Plan, What it rests on.

## The figure follows the hand

While the budget slider moves, the page shows the matching step of a list that the service has already worked out. Then the full answer replaces it. **No figure is calculated in the browser.** While an answer is on its way, the old one is dimmed and marked as being updated. It never stands as the answer for new assumptions.

After each change one sentence says what came in and what went out. Screen readers hear the same sentence.

## Plan or record?

| | Record | Plan |
|---|---|---|
| Words | "Locked report", "approved" | "Planning estimate" |
| Line | Solid grey: reference | Coloured |
| Costs | – | `ILLUSTRATIVE COST`, if invented |
| Savings | – | `ILLUSTRATIVE ENGINEERING ASSUMPTION`, if invented |

## States

| State | What the page does |
|---|---|
| Loading | Frame of the page with a sentence; nothing jumps |
| No base year | The reason, the missing months, the way to them |
| A measure lacks a value | "Not eligible", with the name of the value |
| No plan possible | The reason and the figure that would help. No old plan stays |
| No connection, error | Message with "Try again"; the old plan disappears |

## Tests

[p06-decarbonization.spec.ts](../../../tests/e2e/p06-decarbonization.spec.ts): nine tests on desktop, tablet and phone, and in Firefox and WebKit. They cover the figures against the service, the slider by keyboard, a missing value, a target out of reach, a base year with gaps, all views, versions with two people, no connection, and Bangla in dark without motion. axe finds no fault in the views and dialogs. Results: [16](16_FULL_REGRESSION_AND_CI.md).

## What the visual check changed

| Seen | Repaired |
|---|---|
| Large figures broke over two lines | Shorter units, other grid |
| "+0 %" for a measure without effect | "no change" |
| The total line had the colour of Scope 1 | Own colour |
| Running sum hard to see in dark | Outline in the colour of the page |
| A bar cut off on phones | Narrower bars |
| A single full stop in Bangla | Text put together differently |
| Printed document without units and with repeated sources | Units added, sources listed once |
| Two regions with the same name for screen readers | Own names |

## Pictures

[evidence/screens](evidence/screens/), taken from the committed build.

| | English, light, 1440 | Bangla, dark, 1440 | English, light, 390 |
|---|---|---|---|
| Plan | [picture](evidence/screens/en-light-full.png) | [picture](evidence/screens/bn-dark-full.png) | [picture](evidence/screens/en-mobile-full.png) |
| Cost curve | [picture](evidence/screens/en-light-curve.png) | [picture](evidence/screens/bn-dark-curve.png) | [picture](evidence/screens/en-mobile-curve.png) |
| Year by year | [picture](evidence/screens/en-light-years.png) | [picture](evidence/screens/bn-dark-years.png) | [picture](evidence/screens/en-mobile-years.png) |
| What if | [picture](evidence/screens/en-light-whatif.png) | [picture](evidence/screens/bn-dark-whatif.png) | [picture](evidence/screens/en-mobile-whatif.png) |
| One measure | [picture](evidence/screens/en-light-drawer.png) | [picture](evidence/screens/bn-dark-drawer.png) | [picture](evidence/screens/en-mobile-drawer.png) |

In tall pictures of single views the bar at the top of the page lies across the middle. This comes from taking a long area as one picture; on the screen the bar stays at the top.

**All visual review was done by the same agent that wrote the page.** No fluent person has read the Bangla texts. No real screen reader, iPhone, Android phone or projector was used: NOT EVALUATED.
