# 08. From a supplier's answer to Scope 3

## A claim stays a claim

| Step | Figure is |
|---|---|
| Supplier sends it | Claimed |
| Checks run | Claimed, with remarks |
| A person accepts it, not the one who asked | Accepted for use. **Not verified** |
| Line taken over | A **draft** in the Scope 3 ledger |
| Second person approves the draft in the ledger | Part of the inventory |

No path leads from a supplier to an approved or locked value. The draft goes through the function and the review that a typed record goes through. A locked period refuses it.

## What the checks find

| Stops acceptance | Remark only |
|---|---|
| Item, quantity, evidence, method or source of the factor missing | Uncertainty not stated |
| Unit, period or boundary differs from the request | Claim not verified by a third party |
| Two lines for the same thing, or overlapping periods | Document ends before the period |
| Shared site without a rule for sharing; joint ownership without a share | Two statements that differ by more than three times |
| Conflict with an earlier accepted figure (more than 1 %) | Item that nobody asked for |
| Document taken back | |

Units are not converted silently: "t" instead of "kg" stops acceptance. A missing quantity is missing, not zero.

## Counted twice?

| Danger | Protection |
|---|---|
| The same line taken over twice | A rule in the database: one draft for each line |
| Same goods in two requests | Shown as a conflict or duplicate if item, site, product and period agree. **Goods described with other words are not recognised** |
| Supplier figure beside a spend-based estimate for the same purchase | **Not found automatically.** The page shows both records in their category with their method, and a person has to remove one |
| Goods that appear in two categories | One category for each item, set in the request |

In the demonstration the request is about dyes and auxiliaries, because yarn is already in the ledger.

## View "Supplier data and Scope 3"

For each of the 15 categories: is there an approved record, and how good is its source? For each record its method and remarks. "No record" is shown as a gap and never as zero. There is **no quality score**: no accepted scale would support one.

## Demonstration

| Line | Quantity | Emissions claimed | In the ledger after acceptance |
|---|---|---|---|
| Reactive dyes | 42,000 kg | 252,000 kg CO₂e | Draft |
| Auxiliaries | 95,000 kg | 171,000 kg CO₂e | Draft |

The total of the year does not change until a second person approves the drafts.

## Limits

- Whether a claimed factor is right for the product needs a person with knowledge of the matter.
- The checks compare what is written, not what is in the document.
- No real supplier has used this yet.
