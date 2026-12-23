# 07. From question to sourced answer

An answer is put together by rules, not written by a language model. Every sentence is a quote, a table cell or a stored figure of the ledger.

## The order of the checks

| # | Check | If it fails |
|---|---|---|
| 1 | May this person ask? | `permission_denied` |
| 2 | Does the question ask to change something, to reveal secrets, or to declare compliance? | Refused before any search |
| 3 | Is it about the organization's own figures, records or documents? | A read-only tool answers from the database, not from passages |
| 4 | Search, only in what this person may read | |
| 5 | Is a named document, edition or law in the sources? | `NAME_NOT_IN_SOURCES`, `EDITION_NOT_IN_SOURCES` |
| 6 | Is a named bill, account or meter in the passages? | Only passages with that number are used, else refused |
| 7 | Does the question ask for a value? Then exactly one row, column, unit and page must fit | `ROW_NOT_IN_TABLE`, `CELL_WITHOUT_VALUE`, or a question back |
| 8 | Does the question name what the value is for? | `NOTHING_NAMED` |
| 9 | Are its words known? | `WORDS_NOT_IN_SOURCES` |
| 10 | Does one passage hold at least half of what it is about? | `NO_PASSAGE_ON_QUESTION` |
| 11 | Every number in the answer must stand in its source, as a number of its own | The sentence is dropped |

Files: `copilot_tools.py`, `context_assembler.py`, `evidence_sufficiency.py`, `table_cells.py` in `inference/esg_rag/`.

## Limits of the context

At most three tool calls and two searches for a question. At most six passages and 6,000 characters. The question itself: 2,000 characters.

## A citation

| Field | Example |
|---|---|
| Document, publisher | 2006 IPCC Guidelines Vol. 2 Ch. 2, IPCC |
| Edition and date | From the registry or the evidence record |
| Page, heading | 16, Table 2.2 |
| Exact text | As stored; opens on click |
| Hash of the passage and the file | Compared again when the citation is opened |
| Kind | Official, demonstration, own document (approved or not) |
| Evidence record | For own documents: opens the vault at that page |

Citation numbers are given by the server. A number the server did not give does not exist, and a changed passage is reported as changed. Tests with forged and foreign numbers: `test_esg_rag_grounding_security_04br`, `test_esg_p04_copilot`.

A figure from the ledger carries **no** citation to a passage. It names the stored records and the calculation instead, so no text is shown as proof of a number it does not contain.

## Numbers from a scan

The text of a scanned bill contains misreadings. So its numbers are quoted only as a person left them:

| On the scan | In an answer |
|---|---|
| Confirmed by a person | As printed |
| Corrected by a person | "1,900,800 BDT [corrected by a person]" |
| Rejected, or read but never checked | "[not checked]", or left out |

For other scanned documents the reviewer approves the whole text; numbers read with a confidence below 0.75 are left out. Text from a digital PDF is quoted as it is.

## Documents that disagree

Two approved documents with different figures for the same thing are both shown, with the difference. They are compared only if period, facility and printed account or meter are the same. The Copilot does not choose between them.

## What is not measured

There is no reading comprehension. The Copilot quotes the passage that shares the most words with the question. If the right sentence uses other words, it may quote a neighbouring one. [09](09_ABSTENTION_AND_GROUNDING_EVALUATION.md) shows how often.
