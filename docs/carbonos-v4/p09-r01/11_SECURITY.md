# 11. Security

**This is an internal check by the author of the software. It is not an audit, not a penetration test and no certificate.**

## State of the gates

| Gate | State |
|---|---|
| G00-A: isolated software | Open, by decision of the owner of 25 December 2026 |
| G00-B: connections to the outside, G00-C: real devices, G00-D: production | **BLOCKED** |
| P01 | **BLOCKED.** The exposed OpenWeather and Blynk keys count as compromised until their owners confirm replacement. Nobody has confirmed it to us, and nobody here tried the keys |

## What the opponent tried

| Attack | Result | Test |
|---|---|---|
| Nonsense in every new address: null characters, broken Unicode, huge numbers, lists, SQL, paths | Two real faults found (500 instead of a refusal), repaired for the whole platform | `test_esg_p09_r01_adversary.py` |
| Impossible characters in the path of every address with an identifier | Refusals only | same |
| 700 damaged messages from a gateway | No internal error, nothing false stored | same |
| Reading and writing across facilities and organizations | 0 successes | [06](06_FACILITY_AUTHORIZATION.md); sweep over all addresses with identifiers |
| Listening, changing, repeating, cutting the line | No effect | [08](08_ENCRYPTED_TRANSPORT.md) |
| Killing the process, cutting the database connection, many processes at once | Nothing half-written, nothing twice | [07](07_AUTOMATED_INCIDENTS.md) |
| A way from simulated meters into the ledger | None. All tables of the ledger are the same, row by row, before and after a check, an archive and a change of access | adversarial tests |
| 94 planted errors in the program | 94 noticed. At first 84 of 91; tests were added for the other seven, and three errors more were planted | [list](evidence/planted-errors.txt) |

## New surface and its answer

| New | Risk | Answer |
|---|---|---|
| Process with a view of all organizations | Leak between organizations | It sees which facility is due. For the work it enters one organization and one facility |
| Notices | Data leaves the platform | One receiver, a file on the same computer; another one needs code and a migration |
| Archive files | A second place with readings | The store of the documents: encrypted with a key if one is set, name is the checksum. Nobody can download them |
| Example gateway | Used against real services | Connects to its own computer only |
| Invented certificates | Taken for real ones | Made during the test and thrown away; none is in the repository |

## Open, for the owner

1. Replace the exposed keys and look at their usage. The keys stay readable in the history of the repository.
2. Protect `main`; switch on secret scanning and push protection.
3. A security test from outside, on a real server with proxy and certificate.
4. Every push to GitHub starts a preview by Vercel, and every push to `main` starts a production deployment of the web pages. No setting was changed here.
