# 12. Security, privacy and separation

## The first exception to "one organization only"

Until P06 no organization could see any row of another one. P07 needs exactly one exception, and makes it as narrow as possible: **named tables, one relationship, only while it is active.** There is no bypass for the service.

| Who reads | What | Condition |
|---|---|---|
| Buyer | Submissions sent to it | Relationship active |
| Buyer | Entries of shared documents (name, kind, dates, hash) and the file through the service | Relationship active and the document not taken back |
| Supplier | Requests and decisions that concern it | Relationship active |
| Holder of an invitation | That one row | Only the hash of their own code; to answer, also the invited, verified address |
| Everybody else | Nothing | |

Nobody writes into the other organization's rows. The supplier may change one thing in the buyer's relationship: accept it or end it.

## Two layers

| Layer | Tested by |
|---|---|
| The service checks the side, role and state in every function | Every new address with the wrong side, the wrong role and a foreign organization; answer 404 |
| PostgreSQL applies the same rules to each row | Three tests with the database role of the service, without the service: each side sees its part only while the relationship is active; no side writes the other's rows; a code opens one row |

The sweep between organizations (`test_esg_cross_tenant_sweep`) covers all new addresses. SQLite has no such rules; there only the first layer protects.

## Attempts that fail

| Attempt | Answer |
|---|---|
| Buyer A opens the request or answer of buyer B | 404 |
| Somebody knows the number of a document or relationship | 404 |
| Invitation forwarded to another address, or used twice | 404, the same text as for an unknown code |
| Buyer opens a file after it was taken back or the relationship ended | 404 |
| Contributor opens a confidential answer | Hidden; file 404 |
| The person who asked accepts the answer | 403; the database refuses it as well |
| Accepting with an open finding that stops acceptance | 409 |
| Changing or deleting a submission, decision, record or review | Refused by the database |
| A changed file in the store | Refused, the hash no longer fits |
| Extra fields, endless numbers, very long texts | 422 |
| Formulas in a CSV | Defused |

## Data

| Question | Answer |
|---|---|
| Prices and offers? | **There is no field for them.** An answer can be marked confidential; then owner, administrator and controller read it |
| Which personal data? | Name and e-mail address of the invited person, sign-in names in the history |
| Outside services? | None. No mail, no language model, no official portal |
| Real filings? | None. There is no function for it |
| What is in the history? | Who did what and when, on both sides, each in its own organization |
| Accounting | No function of P07 writes to a locked report, a calculation or an approved record. A test compares every row before and after |

## Limits

- No outside penetration test. The author of the code wrote the tests.
- Whoever has seen a figure or saved a file has it. Ending the relationship cannot call it back.
- Buyer and supplier need their own agreement on data protection; the consent text does not replace it, and no lawyer has read it.
- The code of an invitation is passed on by the buyer. A person who also controls the invited mailbox can accept it.
- The owner of the database can remove the rules, known since P01.
- **Uploads need a malware scanner** on a real server; without one the service refuses them (open since P04).

## Exposed keys (P01)

**The OpenWeather and Blynk keys in the public history remain compromised** until they are replaced and the old ones are confirmed dead. P07 did not touch or use them.
