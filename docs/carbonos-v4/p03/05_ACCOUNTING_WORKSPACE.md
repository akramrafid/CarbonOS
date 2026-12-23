# 05. Accounting workspace

The rules of P01 and P02 are enforced by the service and were not changed. This phase changed how people see and follow them.

## Ledger

| Before | Now |
|---|---|
| Rows of two lines, 3,880 px for a page | One line, about 1,900 to 2,050 px |
| The activity filter did nothing | Works |
| Search and order looked at the page shown | The service searches and orders the whole period |
| Evidence and calculation on other pages | A drawer beside the table: evidence, formula, factor, share, history |

Filters for facility, activity, state and dates. Arrow keys move between rows. On a phone each record is a block with labels. Units of different kinds are never ranked against each other.

## Emission factors

A list with value, range, dates and state. The details show the source with page and fingerprint, all versions, where the factor is used, and who proposed and approved it. A new factor opens in a side panel in four groups instead of 18 fields above the list.

The buttons follow the rights of the role, and the service checks them again. A Bangladesh grid factor without a document is shown as "Not ready for a real report".

## Locking a period

Six steps: finish drafts and rejected records, look at missing months, approve, calculate, lock, report. Each says done, to do, blocked or not known, and why. Missing months are an open point and not a barrier, because the report names them. **A step is never a way around an approval.** The lock button appears only for a role that may lock, and the service refuses the lock while something is open.

## Base year (hand-over item D)

The base year has its own view with three decisions: which year, which changes, which recalculation. Each names the person who proposed and the one who must decide.

An applied change used to show "—" as its effect. It now shows the effect the service stored with the recalculation, by scope, with the method and the version it belongs to. If one scope was never given, the page says that the effect is not known. Tests: `baseYearModel.test.mjs`, `p02-accounting.spec.ts`.

## Other sections

| Section | Change |
|---|---|
| Compliance | Requirements first, boundaries second, base year in its own view. Gaps have codes, so both languages can name them |
| Metrics, supply chain | Shared table and filters. Scope 3 shows all 15 categories, with "no record" where there is none |
| Evidence | The bill, the suggested values and their places side by side |
| Audit trail | Readable sentences, 3,585 px instead of 16,024. The export keeps the original codes |
| Team, settings | Roles and rights in words |
| Copilot | Marked experimental; answers only from documents and says when it cannot |
