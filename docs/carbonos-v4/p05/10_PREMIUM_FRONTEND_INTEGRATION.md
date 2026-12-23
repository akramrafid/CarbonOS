# 10. Interface

`/platform/esg?section=climate`, in the group "Intelligence & planning", marked **Experimental**. It uses the components, colours and type of P03. No new package.

## Three views

| View | Shows |
|---|---|
| **Forecast** | One figure in large type with "≈", its range in words, the same month last year, how much history was used, what to keep in mind. Then the chart, and both methods with their past error |
| **Unusual records** | Button for the check, time of the last check, filters, flags by month and plant, list. Each flag opens with what was found, what to do next, its records and its history |
| **How well it works** | Saved estimates against what came, state of the data, results of the public tests, registry of methods |

All choices are in the address, so a link opens the same view.

## Estimate or record?

A reader must never take one for the other.

| | Recorded | Estimated |
|---|---|---|
| Line | Solid | Dashed, with a band for the range |
| Figure | All digits of the ledger | Three digits and "≈" |
| Words | "Approved records" | "Model estimate" with its own mark |
| Table | "recorded" | "estimate", with low and high |

"Estimates, not reported emissions. Reports use approved ledger records only" stands below the figure. A missing month breaks the line; it is not drawn as zero and not bridged.

## If there is no forecast

The page gives the reason, the plant and the months, and what would help. In the demonstration the whole organization has 23 of 24 months. The page then shows a plant that has a complete history, and says that it does so.

## The chart

One component, [TimeChart.jsx](../../../src/components/ui/charts/TimeChart.jsx).

| Need | Answer |
|---|---|
| Mouse or finger | A line with the values of the month |
| Keyboard | Arrow keys, Home and End move through the months |
| Screen reader | The value of the month is spoken, with "estimate" or "no record" |
| Without the picture | A table with the same figures |
| Colour blindness | The colours pass the check of separation in light and dark; line style carries the same meaning |
| Scale | If it does not start at zero, a line below says so |

## Languages

All texts are in English and Bangla, in files of their own that load only with this section. Refusals and errors come as codes, and the page has words for each; a test fails if one is missing. New terms are in the [glossary](../p03/GLOSSARY_EN_BN.md).

**No fluent person has read the Bangla texts of P05.**

## An older fault, found and fixed

Dialogs inside some page sections took a margin of 16 pixels and stuck out below the screen. This affected dialogs of earlier phases too. [Dialog.jsx](../../../src/components/ui/Dialog.jsx) now excludes it.

## Tests

`p05-climate.spec.ts`: seven tests on desktop, tablet and phone, and in Firefox and WebKit. They cover the estimate, the keyboard, a refusal, a flag from finding to closing with unchanged totals, an auditor who may not change anything, saving, Bangla, and an unreachable service. axe reports no fault. Results: [14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md).

## Pictures

[evidence/screens](evidence/screens/): 28 pictures of the committed build. English light and Bangla dark at 1440 pixels, English dark and Bangla light at 390.

| | English, light | Bangla, dark |
|---|---|---|
| Forecast | [picture](evidence/screens/forecast-en-light-1440.png) | [picture](evidence/screens/forecast-bn-dark-1440.png) |
| No forecast, with the reason | [picture](evidence/screens/no-forecast-en-light-1440.png) | [picture](evidence/screens/no-forecast-bn-dark-1440.png) |
| Data and method | [picture](evidence/screens/method-en-light-1440.png) | [picture](evidence/screens/method-bn-dark-1440.png) |
| Flags | [picture](evidence/screens/flags-en-light-1440.png) | [picture](evidence/screens/flags-bn-dark-1440.png) |
| One flag | [picture](evidence/screens/one-flag-en-light-1440.png) | [picture](evidence/screens/one-flag-bn-dark-1440.png) |
| How well it works | [picture](evidence/screens/review-en-light-1440.png) | [picture](evidence/screens/review-bn-dark-1440.png) |

In tall pictures of the phone, the menu bar appears in the middle. This comes from taking the whole page as one picture; on a phone the bar is at the bottom.

**All visual review was done by the same agent that wrote the pages.** No real screen reader, iPhone or Android phone was used.
