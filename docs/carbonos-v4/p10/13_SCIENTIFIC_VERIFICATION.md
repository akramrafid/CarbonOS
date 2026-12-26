# 13. Checking the rules and the arithmetic

> Internal verification. The second program was written by the same author from the published texts. It is no assurance by a scientist or an accredited body.

## A second program

`tests/validation/carbon_reference.py` imports nothing from the modules it checks. It holds its own copy of the conditions, typed again from the texts.

| Checked | How | Result |
|---|---|---|
| Conditions and limits | Both copies compared | The same |
| Answer for a method | 5,000 random cases | The same in all |
| Additionality | 5,000 random files | The same in all |
| Rating of permanence | 5,000 random ratings | The same in all |
| Amounts in a block | 10,000 random sequences; the second program follows **each unit** by itself | The same in all |
| What-if calculation | 5,000 random cases in exact fractions | Within 1 in 1,000,000,000 |

## Statements that must never appear

| Statement | Cases with it |
|---|---|
| "Applicable" with missing evidence, an unread text or a method not in force | 0 |
| "Eligible" or "additional" as an answer | 0 |
| A filled-in form that passes the additionality step | 0 |
| A buffer percentage without the accepted file of the official tool | 0 |
| A serial number or a status "issued" made by the program | 0 |

## Do the tests notice errors?

| Module | Program errors planted by a tool and noticed | Limit |
|---|---|---|
| `carbon_rules` | 96.6 % | 80 % |
| `carbon_integrity` | 97.4 % | 80 % |
| `carbon_market` | 92.1 % | 80 % |

Of 65 errors planted by hand, 65 were noticed.

## What was read, and what was not

Five methods rest on a text that was read ([04](04_METHODOLOGY_INVENTORY.md)). For the others the program says "needs a specialist". The reader was a program and not a person with experience in carbon projects. **A specialist should compare the conditions with the texts before anybody relies on them.**

## Failed or given up

| Attempt | Outcome |
|---|---|
| "Yes" as an answer to common practice | Wrong: the methods set a rate. Now a gap |
| Opening the adopted text of A6.4-AMM-003 | The server refused. The method stays "not read" |
| Delivering a price series | No free source with a clear licence. Left out |
| Calculating an amount for the example | Not done: no measured inputs. An invented amount would look like a result |
| Search for unusual energy use (P09) | **Not repeated**, as decided by the owner. It stays switched off and its requirement stays unmet |
