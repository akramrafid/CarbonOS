# 08. Registry of methods

File: [climate_models.json](../../../inference/esg_rag/climate_models.json), also at `GET /api/esg/climate/models` and in the page "How well it works".

## Entries

| Entry | Class | In the product |
|---|---|---|
| `seasonal_naive`: same month last year | Baseline | Yes |
| `fading_growth_1_0.7`: corrected by the newest yearly change | Validated internally | Yes |
| `gradient_boosting` | Research candidate | No |
| `carbonos-anomaly-1`: the statistical rules | Validated internally | Yes |

| Class | Meaning |
|---|---|
| Baseline | What every other method has to beat |
| Research candidate | Compared, not used |
| Validated internally | Met the conditions fixed beforehand on public data, **checked by the same team** |
| Demonstration | For fictional data only |
| Approved for use | Approved by the organization after an outside review on real data. **No entry has this class** |
| Retired | No longer used |

`approved_for_deployment` is false for every entry. A green CI does not change that, and a test fails if somebody sets it without the class.

## What an entry holds

Family, version, class, way of use, approval; parameters, input ("monthly values of the series itself; no other input"), seed (none needed), software; data with hash, period of the test, horizons; errors by distance, coverage and width; state of the range; conditions of use; limits; evidence; what it replaces.

There is **no training and no model file**. A forecast is worked out from the approved months at each request.

## Tied to the exact code

| Hash | Of |
|---|---|
| `0dad3c82…` | Forecasting engine |
| `6d905e7c…` | Statistical rules |
| `094102fb…` | List of the public data |

- If the engine file differs from its entry, the service refuses to forecast (`MODEL_VERSION_MISMATCH`).
- A test compares the rules, the data and every published figure with the evidence files.
- **So a change of one character in the engine needs a new evaluation.** The confirmation customers are used up. A new method needs new data for its confirmation.

## Saved forecasts

A person can keep a forecast. The service calculates it again; it takes no number from the browser. The row holds the whole answer with its hash, model and data version, person and time. Database triggers refuse changes and deletion, except when a demonstration is reset. The same question on the same data gives the same row.

## Looking back

The page "How well it works" is worked out when somebody opens it.

| Question | Shown |
|---|---|
| Were the saved forecasts right? | Each month against what was approved later; error of both methods |
| Did the range hold? | Share inside, only from 20 results on |
| Have the data changed? | Last three months against the same three a year before, for each series |
| Are months missing? Are data old? | For each series; "old" after three months |
| Too many flags? | Number by state; share dismissed, only from 20 decisions on |
| Is it the evaluated code? | Hash compared with the registry |

**This is not live monitoring.** No schedule runs behind it, and nobody is warned if it gets worse.

## Changing a method

1. Write the rules of the test and commit them.
2. Choose on one part of the data. Freeze with hashes.
3. Confirm once on data nobody has used.
4. New entry with `supersedes`; the old one becomes "retired". Review in Git by a second person.
