# 10. Security and privacy

## Who may do what

| Action | Roles | Extra rule |
|---|---|---|
| See documents of the own organization | All members with reading rights | |
| Upload, check values | Owner, ESG admin, data contributor, facility manager | |
| Approve or reject | Owner, ESG admin, auditor, sustainability controller, external reviewer | Not the uploader, not the person who checked the values |
| Post a bill to the ledger | Those who may upload | Bill approved first; the activity then needs its own second person |
| Ask the Copilot | All with reading rights | Read-only |
| Reading service | No person | Ends at NEEDS_REVIEW |

## Separation of organizations

Three layers, each tested:

1. Every query filters by the organization of the sign-in. Numbers sent by the client are ignored.
2. PostgreSQL row-level rules cover the new table too (migration 0018), also if a query forgets the filter.
3. The reading service opens one organization at a time.

All new addresses with a record number are in `test_esg_cross_tenant_sweep`. A foreign document answers 404, the same as one that does not exist. The Copilot searches only passages of the caller's organization and re-checks each citation when it is opened.

The suite ran on PostgreSQL 16 with these rules active: see [14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md).

## Files

| Risk | Answer |
|---|---|
| Storage | Encrypted with AES-GCM; name is the hash |
| Path in the file name | Never used as a path |
| Active content | The original never opens in the browser; a new picture of the page does |
| Broken or hostile file | Child process with limits, without database address, key or token |
| Malware | [02](02_DOCUMENT_INGESTION_ARCHITECTURE.md). Without a scanner a production service refuses |
| Traces | Reading an original writes an audit event |
| Deletion | With `ESG_RETAIN_SOURCE_DOCUMENTS=false` the file goes after reading; values, hash and history stay |

## Error messages

Stable codes, no library text, no file path, no hint whether a foreign document exists.

## Privacy

- Nothing leaves the machine: Tesseract, search and answers are local. No analytics were added.
- Questions and answers are not logged.
- The evaluation contains no real bill, customer or account.
- Bills carry names, addresses and account numbers. Before real use the owner needs a retention period and a legal basis. This is not decided.

## Limits

- **No outside penetration test.** All tests were written by the author of the code.
- No real ClamAV was running.
- On macOS the memory limit of the child process does not work; on Linux it does. The time limit works on both.
- The program libraries of the reading process are part of the service's requirements since `3db0a5a`. Before that a fresh installation could not read any document. It failed closed: nothing was invented.
- Passages are kept in the clear in the database; only the original file is encrypted.
- The roles of the database on a real server are untested (open from P02).

## Exposed keys (P01)

**The OpenWeather and Blynk keys in the public history remain compromised** until they are replaced and the old ones are confirmed dead. P04 did not touch or use them. The secret scan covers the new commits: [14](14_FULL_REGRESSION_AND_CI_EVIDENCE.md).
