# 04. Command Center and the frame

## Four questions, one screen

| Question | Answered by |
|---|---|
| What was emitted? | One total in tonnes for the chosen period, with the scopes below it |
| How complete is it? | A row for each facility and activity: months with records, months without |
| What waits for a person? | "Needs attention": records to review, rejected ones, factors to approve, activities without a factor. Each line opens its list |
| What changed? | Every period side by side, with the same scale |

For the last question, the page shows both periods and does not print a difference. The service has no such figure, and the browser must not calculate one.

Below or beside it: the 95 % range of each scope, Scope 3 by category with the missing ones named, facilities, readiness for a report, the latest events, and "How this was calculated" with method, factors, author, time and fingerprint of the inputs.

## Where the figures come from

Every figure is a field in an answer of the service. The browser divides kilograms by 1,000 and rounds for display. The total over all scopes is the service's own `total_location_based_kg`.

| Situation | What the page says |
|---|---|
| Nothing calculated | "No calculation run for this period yet" |
| The calculation could not be read | "Total not shown: part of the data could not be read", and "not loaded" in every period |
| A scope without records | "no record", never 0 |
| Range not known | The reason and the number of sources without a value |
| The service is gone | One message with "Try again", no figure |

The last two failures looked like an empty account until `3db3cca`. Tests: `esg-demo-failures.spec.ts`.

## The frame

- **Rail** with 13 sections in groups, experimental ones marked. It folds to icons.
- **Header** with place, search (⌘K), review queue, language, theme and role.
- **Full width.** From 1,800 px a third column keeps the evidence open.
- **Phone**: a bar with four places and a menu. Tables become blocks.
- The demonstration notice stays on every page of a demonstration and names the data as invented.

Organisation, period and facility are chosen at the top of a section and kept in the address, so a link opens the same view.

## Presentation mode

"Present" starts a walk of nine steps through the real pages. It adds one bar with a sentence for each step, and hides the rail, the header tools and the demonstration controls it does not need. The notice "Fictional company, real calculation. Not assured." stays in the bar at every step. Nothing is recorded in advance. Details: [13](13_EXECUTIVE_DEMO_EXPERIENCE.md).
