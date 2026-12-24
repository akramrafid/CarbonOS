# 15. Calculated a second way

"Independent" means here: **a second program**, written in another way, by the same author. A person from outside has not checked it.

## What was compared

| | Main program | Second program |
|---|---|---|
| Files | [cbam.py](../../../inference/esg_rag/cbam.py), [footprint.py](../../../inference/esg_rag/footprint.py) | [compliance_reference.py](../../../tests/validation/compliance_reference.py) |
| Numbers | Floating point | Exact fractions |
| Way for CBAM | Attributes emissions to the process, then shares them | One figure for each functional unit, then times the units |
| Shared | – | Only the table of default values |

| Cases | Number | Largest difference allowed | Found |
|---|---|---|---|
| CBAM, worked out by hand | 9 | 1 in 1,000 million | **0** |
| Product footprint, worked out by hand | 3 | 1 in 1,000 million | **0** |
| CBAM, random: steel and cement, up to 4 goods, up to 3 input goods, four years | 3,000 | 1 in 1,000 million | **0** |

List: [golden-cases.json](evidence/golden-cases.json).

## The cases the specification asks for

| Case | Result | Where |
|---|---|---|
| One factory, one product | 0.075 t per tonne; 503.3 kg per unit | By hand |
| One factory, several products | Shares add up to the factory; the rest is shown | By hand |
| Two processes | Each good gets only its own process | By hand |
| Purchased goods, default value | 3.996 × 1.10 × 20,600 t + 1,500 t, over 20,000 t = **4.602468** | By hand |
| Purchased goods, actual value | 2.075 | By hand |
| Cement by clinker, fertiliser by nitrogen | 0.99 and 0.66; 0.2 and 0.46 | By hand |
| Exported heat | Deducted; never below zero | By hand and test |
| Missing production, source, factor | Refused, with the field named | Tests |
| Wrong product scope (textiles) | Refused | Tests |
| Wrong units | Refused | Tests |
| The same emissions in two steps or two processes | Refused or not possible | Tests |
| Supplier figures in Scope 3 | 252,000 + 171,000 kg arrive as two drafts, once each | [test_esg_p07_demo.py](../../../tests/test_esg_p07_demo.py) |
| Old and new version of a standard on the days around the change | 31 December 2026 and 1 January 2027 | Tests |

## The default values

They were taken from the web version of Implementing Regulation (EU) 2026/1740. For this check they were read **a second time from the PDF of the Official Journal** with another program:

| Table | Values in the software | Equal | Different |
|---|---|---|---|
| Bangladesh | 57 | 57 | 0 |
| Other countries and territories | 260 | 260 (two of them compared by eye, because the PDF breaks the line) | 0 |
| Origin unknown | 260 | 260 | 0 |

No code with a value is missing.

## Would an error be noticed?

[compliance_planted.py](../../../tests/validation/compliance_planted.py) puts one error at a time into a copy of the programs and runs the tests.

| | |
|---|---|
| First run | 29 of 31 noticed. Two tests were missing: more heat sold than emitted, and a supplier line from another year (this one was tested only through the whole service) |
| After adding them | **31 of 31** |

Among the planted errors: mark-up forgotten, clinker ignored, purchased steel counted as nothing, whole factory in one product, a future standard as a present duty, an unread text treated as read, a claim without evidence accepted.

## The ledger

Unchanged ([18](18_FULL_REGRESSION_AND_CI.md)). Facility emissions in a footprint are read from its calculation; a test compares them line by line.

## Not verified

- Real installations: no data.
- The method by a CBAM or footprint specialist: open.
