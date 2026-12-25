# 09. How long readings are kept

**Nothing in this platform deletes a reading, and nothing here runs by itself.** Without an approved policy everything is kept without end. That is the safe default.

| Step | Rule |
|---|---|
| Propose | An administrator says after how many days readings are copied into an archive file and, if wanted, after how many days they would no longer be needed. Archiving comes first |
| Decide | **Another person** approves or refuses, with a reason. The newest approved version counts |
| Bounds | Archiving not before 7 days, the end not before five years. Both bounds are our careful choice and not taken from a law |
| Hold | While a hold is set, nothing counts as past its time |
| Overview | Shows for each facility how many readings a policy would concern, and how many of them are **still needed** by a draft or record of the ledger or an open incident |
| Archive file | A copy with a checksum. Files follow each other without a gap. "Check" compares the file with its checksum and with the readings in the database. Encrypted if a key is set |

Outside a demonstration workspace a policy can be written down and discussed, but **not approved** (`RETENTION_NOT_RELEASED`). The law, the contract with the utility, the auditor and the owner have to decide first.

## Tests

14 tests in `test_esg_p09_retention.py` and one in the browser. Among them: no code deletes readings (the program text is searched); a changed, shortened or missing file is noticed; days without readings belong to the next file, so nobody takes them for lost; if the file cannot be written there is no record of it; the database itself refuses to remove readings and records of a real organization.

The only deletion in the platform is that of a whole expired demonstration workspace, which is older than this work.

## Limits

- Copies stand beside the original, on the same computer. **This is no backup.**
- There is no way back from a file into the database, because nothing is removed from it.
- A file holds at most two million readings; the next one continues there.
- No period is recommended. Which one the law of Bangladesh requires was not examined.
