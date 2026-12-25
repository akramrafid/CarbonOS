# 11. Interface

All new pages use the components, colours and type of P03. No new design language, no new package.

## Evidence vault

`/platform/esg?section=evidence`, with `doc` and `page` in the address, so a link opens one document at one page.

| Part | Content |
|---|---|
| List | Type, facility, period, state, who has to act |
| Upload | Two steps: what it is, then the file. The state comes from the service; there is no invented progress bar |
| Record | Original page, text as read, origin, uploader, hash, reader version, malware scan ("not scanned" if so), findings, history |
| Checking a bill | Page with the place of each value; confirm or correct; unsure values are marked in words, not only by colour |
| Decision | Approve or reject with a reason. A person who may not decide sees why |
| Failures | Own texts for: queue full, duplicate, damaged file, no scanner, no text recognition, service unreachable |

Components: `src/views/platform/esg/evidence/`, `BillIntakeWizard.jsx`.

## Copilot

`/platform/esg?section=copilot`.

| Part | Content |
|---|---|
| Question | Suggestions for own figures, documents, sources |
| Answer | Statements, each with its sources; figures of the ledger with their records |
| Source | Opens the exact passage, or the page in the vault |
| Refusal | Title, reason and what would help. Different kinds look and read differently |
| Tools used | Only those that really ran |
| Reference sources | New: all known documents with edition, kind and whether they may be cited |
| Label | "Experimental" in the menu, "read-only" on the page |

## Language

P03 left English refusals inside Bangla answers. The service now sends codes (`refusal_details.code`, `X-Error-Code`), and the page words them in the reader's language. Quotes stay in the language of the document and are marked as such for a screen reader.

**No fluent person has read the Bangla texts of P04.**

## Keyboard and screen reader

Every step works with the keyboard. Citations jump to their source and move the focus. axe found one fault in P04, a section and its table with the same name; it is fixed (`0cb920e`). **No real screen reader was used.**

## Pictures

In [evidence/screens](evidence/screens/): vault list, record of a bill, upload, answer, refusal and source list; English and Bangla, light and dark, 1440 and 390 px.
**All visual review was done by the same agent that wrote the pages.**
