# 07. The book of units

> CarbonOS issues nothing, sells nothing and moves nothing. The book writes down what stands on a registry's document. The units exist in the registry, not here.

## Two kinds, never mixed

| | Example workspace | Real workspace |
|---|---|---|
| Kind | `SIMULATED` | `RECORDED_FROM_REGISTRY_DOCUMENT` |
| Serial number | Must begin with `SIM-` | Must not begin with `SIM` |
| Document | Must have none | The registry's document, accepted by a second person |
| Can change to the other kind | No. The database refuses it | No |

An organization has one kind only, so no sum can mix them.

## A block

Programme, project number and issuance number in the registry, prefix, first and last number, suffix, vintage, holder. All of it is **typed by a person from the document**. The quantity must equal the length of the range.

## What can happen to units

| Entry | Meaning |
|---|---|
| `RETIRED` | Used, and for whom |
| `CANCELLED` | Taken out |
| `TRANSFERRED` | Given to a new holder, who must be named |
| `REVERSED` | The stored carbon behind them was lost. It can touch units that were used already |

```mermaid
flowchart LR
    P[One person types it] --> H[Held: nobody else can use these units]
    H -->|second person| A[Confirmed]
    H -->|second person| R[Returned: free again]
    A -->|mistake: one asks, another confirms| V[Taken back. Both rows stay]
```

## Rules kept by the database itself

These hold even when somebody goes around the service:

1. Two blocks never share a number in the same series. Spelling does not help: spaces, dashes and width are made equal first.
2. A unit is retired, cancelled or transferred once.
3. Units must lie in a confirmed block of the same project.
4. Nobody confirms an own entry.
5. Taking back needs two people. A block with used units cannot be taken back.
6. Rows cannot be changed or deleted.

On PostgreSQL a lock for each series and each block puts requests in order, so two at the same moment cannot both see "free".

## Amounts

What is left is **counted from the ranges each time** and never stored. A check adds up every block again. The same request sent twice gives one entry and the same answer.

## No path to "issued"

No table has the status "issued", and no function creates a number. A test reads the whole program for both.

## Outside this book

Selling, buying, payment, a connection to a registry, tokens. None exists.
