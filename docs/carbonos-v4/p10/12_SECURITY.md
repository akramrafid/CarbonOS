# 12. Security

> This is **our own checking**. No outside person tested the security. P01 stays **BLOCKED**: nobody confirmed that the exposed keys were withdrawn. P10 used none of them.

## What was attacked

| Danger from the brief | Protection | Tried | Result |
|---|---|---|---|
| Other organization | Row-level security in PostgreSQL for all seven tables, filter in the service | Every address with an identifier of another organization, on SQLite and PostgreSQL | 0 successes |
| Other facility | The project decides the facility, also in the database | A person with one facility, all reads and writes, also without the routes | 0 |
| Approval without the right | Roles, and never one's own work | Each role on each decision; author with a reviewer's rights | 0 |
| Changed evidence | Fingerprint of record and of source | Rows changed directly in the database; a source changed after linking | All noticed |
| Changed book | Triggers: no change, no deletion | Direct `UPDATE` and `DELETE` | Refused |
| Units recorded twice | Ranges compared under a lock | 40 requests at once, in two projects | 1 success |
| Units used twice | The same | 40 at once for the same units; 40 at once for different units | 1 success; all 40 |
| Harmful file | P10 has **no upload of its own**. Files come through the checked way of P02 and P04 | Tests of those phases | No failure |
| Address in a price | Stored as text, never opened; `https` only | Read in the code | No request leaves |
| Place of a project | Hidden from viewers, left out of files | Viewer, export, error texts | 0 |
| Export without right | Only people who write or review, and each export is logged | Viewer, limited person, stranger | 0 |
| Formula in an exported table | Cells made harmless | `=`, `+`, `-`, `@` at the beginning | None left |
| Changed history | Append only, numbered, audit chain | Direct change | Refused or noticed |
| More rights | A person who belongs to both organizations; an invitation used by another address, twice or too late | Each case | 0 |
| Simulated as real | Origin fixed by the organization, `SIM-` in the number, both checked in the database | By service and by direct insert | 0 |
| Too large or wrong input | Strict models, limits for length and number | Unknown fields, huge numbers, characters that cannot be stored | 422, no internal error |

## Planted errors

65 errors were planted one at a time in the program, for example "the author may confirm" or "a forecast counts". **65 of 65 were noticed.** In one run two showed as "not planted", because the code had changed in the meantime. The two patterns were brought up to date.

## What P10 found in older parts

| Finding | Repair |
|---|---|
| The old project register gave away places of other organizations | [01](01_BASELINE_AUDIT.md), A5 |
| Loading demonstrations could keep a visitor or a save waiting until it failed | [16](16_REGRESSION_AND_CI.md#second-tries) |

## Known limits

| Limit | Meaning |
|---|---|
| Free text | A person can write a place or a name into it. It then goes into the file |
| A reviewer can copy what they read | Ending the access does not take back a copy |
| Accreditation | Not checked |
| An owner who controls two organizations | Could invite themselves under another address. The program sees two identities. Only an outside register of accredited bodies could help |
| Scanner for running web services (HawkScan) | **Not run.** It has no key here and sends its results to an outside service, which this phase does not allow |

## Privacy

People appear in records by their account. In files for others they are numbered. The name and the address of an invited reviewer are visible to the owner's organization. **Nothing is sent by CarbonOS**: the owner hands over the link.
