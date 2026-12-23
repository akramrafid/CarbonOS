# 01. Baseline and visual audit

What P03 started from, measured before the first change.

## Starting point

| | |
|---|---|
| Commit | `5fd4aeaa28e98ca26ce5610cfeacdd47d0273e6e`, the last of P02 |
| Branch | `upgrade/carbonos-v4-p03` |
| CI on that commit | All green: esg-ci 51277852641, demo-rehearsal 51277852648, frontend-quality 51277852624 |
| Tests | 619 service tests on each database, 193 JavaScript tests, 628 browser tests in Chromium, 76 in Firefox and WebKit |
| Pages | 29 page files; the workspace is one page with 13 sections |
| Pictures | 141, of every important page: six widths, both languages, both themes. A selection is in [evidence/screens/before](evidence/screens/before) |

## What the pictures showed

| # | Finding | Where | Answered in |
|---|---|---|---|
| V-01 | Five header layers on top of each other before the first figure | Whole workspace | [04](04_COMMAND_CENTER_REDESIGN.md) |
| V-02 | The same bordered card for everything, so nothing stands out | Whole product | [02](02_DESIGN_SYSTEM_AND_BRAND.md) |
| V-03 | Headings in spaced capitals and a typewriter font, lime pills as navigation | Workspace and public pages | [02](02_DESIGN_SYSTEM_AND_BRAND.md) |
| V-04 | Content stops at 1,280 px, so a wide screen is half empty | Workspace | [04](04_COMMAND_CENTER_REDESIGN.md) |
| V-05 | Ledger rows two lines high; 25 records need 3,880 px | Ledger | [05](05_ACCOUNTING_WORKSPACE.md) |
| V-06 | A form with 18 fields is always open above the list of factors | Factors | [05](05_ACCOUNTING_WORKSPACE.md) |
| V-07 | Base year, ownership and disclosures in one page of 3,246 px | Compliance | [05](05_ACCOUNTING_WORKSPACE.md) |
| V-08 | Small map; places, layers and results in separate boxes | Climate Atlas | [07](07_CLIMATE_ATLAS_UI.md) |
| V-09 | Eight numbered chapters with empty areas, 11,055 px on a desktop and 18,900 px on a phone | Homepage | [03](03_HOMEPAGE_TRANSFORMATION.md) |
| V-10 | English panels, dialogs and messages in Bangla mode | Compliance, factors, periods, team, evidence | [08](08_BILINGUAL_AND_WEBKIT_FIX.md) |

## Defects found on the way

The audit was about design. It also found errors in what the pages said. These mattered more than the looks.

| Defect | What was wrong | Commit |
|---|---|---|
| Climate Atlas drew cells without a value as 0 | A missing measurement looked like bare land | `12d88b8` |
| A failed request was shown as "no calculation yet" or "no reporting period yet" | A fault looked like an empty account | `878378f`, `3db3cca` |
| The activity filter of the ledger did nothing; search and order covered only the page shown | A reader could believe that a record does not exist | `3c864f9` |
| The page changed its digits with the browser | The server wrote ১১, WebKit wrote 11, and React rendered the page twice | `c566ff7` |

## Order of work

1. Defects that could mislead a reader.
2. One set of tokens and components, then the frame of the workspace.
3. Sections, homepage, atlas and the other public pages on that base.
4. Loading speed, once the pages had their final content.
5. Pictures, tests and documents.
