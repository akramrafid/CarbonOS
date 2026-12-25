# 14. Packages and exports

## What a package is

The frozen state of **one framework for one period**, to help a person write a report. Never a filing.

| Order in the document | |
|---|---|
| 1 | Notice: not a filing, not a declaration, not legal advice, not assurance |
| 2 | "Fictional demonstration data", if so |
| 3 | **Open points**, each with what is missing and the next step |
| 4 | Requirements with provision, page, whom they bind, state, review |
| 5 | Emissions with state, uncertainty, method version, run and hash |
| 6 | Evidence with file name, hash, status, dates |
| 7 | Supplier figures, marked as claims |
| 8 | Sources with version, address, hash, day of reading |
| 9 | Limitations |

Open points cannot be hidden or taken out: they come from the rules, not from the person who saves. The state is `DRAFT_WITH_OPEN_POINTS`, or `DRAFT_FOR_REVIEW` if none is left. **There is no state "compliant", "final" or "submitted".**

## Forms

| Form | For | Example |
|---|---|---|
| Page to print or save as PDF | Reading | In the application |
| JSON | Machines, archive | [package.json](evidence/exports/package.json), [cbam.json](evidence/exports/cbam.json), [footprint.json](evidence/exports/footprint.json) |
| CSV | Spreadsheets | [package.csv](evidence/exports/package.csv), [cbam.csv](evidence/exports/cbam.csv), [footprint.csv](evidence/exports/footprint.csv) |

Written by [make_evidence.py](evidence/make_evidence.py) with the fictional company. The identifiers in them are random and belong to a throw-away database.

**No official electronic format** was tested: neither the XBRL taxonomies of GRI and IFRS nor the EU registry nor Worldly.

## From a figure back to its origin

Package → run of the calculation and its input hash → approved record → document with hash. For supplier figures: package → decision → version of the answer with hash. The package has a content hash of its own.

## Rules

| Rule | How |
|---|---|
| A saved package does not change | Append-only; a new save is a new version |
| A replaced standard gives no package | Refused with the date |
| A source is withdrawn later | Old packages keep the version they were made with; new ones show the gap |
| Locked reports | Untouched; the package only reads |
| Confidential supplier data | **Never in a package**, for nobody; only the number of lines left out is stated |
| Plans of P06, forecasts of P05 | Not in it |
| Review | By a person other than the author. "Reviewed" means: a colleague has read it |
| Two people save at once | The second is asked to load the newer version |
