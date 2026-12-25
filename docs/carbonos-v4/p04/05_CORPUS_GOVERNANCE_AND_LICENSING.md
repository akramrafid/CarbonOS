# 05. Sources: editions, rights and what may be cited

## What was checked on 23 December 2026

| Document | Finding | State here |
|---|---|---|
| IPCC 2006 Guidelines, Vol. 2, Ch. 1 and 2 | Still in force. The 2019 Refinement is used with them and does not replace them | **Can be cited** |
| Bangladesh NDC 2021 | **No longer current** | Replaced |
| Bangladesh NDC 3.0 | Submitted to the UNFCCC on 29 September 2025; 80 pages | Record and hash; not indexed |
| Environment Conservation Rules 2023 | S.R.O. No. 53-Law/2023, gazette of 5 March 2023, pp. 3009–3115, in force at once. No amendment was found, which does not prove that there is none | Record and hash; not indexed |
| Grid emission factor, Department of Environment | Letter of 23 January 2025, one page | Record and hash; not indexed, **not approved as a factor** |
| GHG Protocol Corporate Standard (2004) and Scope 2 Guidance (2015) | Still the editions in force. The consultation on the new Scope 2 text ended on 31 January 2026 | Copyrighted: record only |

So two of the documents the Copilot was planned to have are present, as before P04. What changed is that every other one now has an exact edition, an address and, where a public file exists, a hash.

## The grid factor letter

The letter gives **0.61 tCO2/MWh for 2019-20 and 0.62 tCO2/MWh for 2020-21 and 2021-22**. It refers to the First Biennial Update Report for the method. It is the first official document found for the open item B-05.

**It was not entered as a factor.** Before that, two people have to answer:

1. Which method is it? Secondary sources call it a combined margin. That suits projects that avoid emissions. A Scope 2 inventory needs an average of the grid.
2. May it be used for a period after June 2022?
3. Does it include losses, and CH4 and N2O?

Until then real reports for Bangladesh stay blocked, as P02 decided.

## The registry

[`inference/esg_rag/corpus/registry.json`](../../../inference/esg_rag/corpus/registry.json) holds for every source: publisher, exact title, edition, publication date, effective date, address, retrieval date, rights, whether it may be passed on, hash, namespace, version, what it replaces, status, and whether it may be cited. It holds no text of any document.

| Tier | Where it lives | May be cited as official |
|---|---|---|
| Official public | Registry; file only if indexed | Only if `citation_eligible` is true |
| Authorised private standard | Registry; the file stays outside the repository | Same, after the owner supplies a licensed copy |
| Tenant-private | Evidence register of that organization. Never in this list | Never; shown as "your own document" |
| Synthetic demonstration | Registry, namespace `demo` | Never |
| Experimental: unchecked summaries | Registry, namespace `demo` | Never |

`corpus_governance.may_cite()` is asked before a file enters the official namespace. It says no if the file is unknown, its hash differs, it was replaced, or the registry breaks one of its own rules. **A correct file in the right folder is therefore not enough.** `tests/test_esg_p04_corpus_governance.py` tries seven ways to break this.

The Copilot page lists all sources with their state, in both languages.

## Hashes

| Document | SHA-256 |
|---|---|
| IPCC Ch. 1 | `e391cd4676d0891cd77f67d3bd76e0e6775386b468ce5ce7ebe2311a6ea1ac45` |
| IPCC Ch. 2 | `a25d9f96d7672df391b328de79d4cfd812c07fe79d5cf4a30d23d82d8f02985b` |
| NDC 2021 | `407e86465249ca94e2f885b81e094a2f07bfa7b5714ea089ac1b772b4ed36a98` |
| NDC 3.0 | `860841fa3ed37025990d89e8eaf81d2ab58b0b45604a9725a4fefa98f9b128d3` |
| ECR 2023 | `21c2b53f98a4e061f4321818c262149c4aaccf44a6f2a8635b152bde43c23c4a` |
| Grid factor letter | `c4ffaedc509087e1a4ce5467e2d054ae2ec62850c9a7f7f18e96a2df42a382e3` |

## Decisions for the owner

1. **The two IPCC chapters are in the public repository since before P04.** The IPCC allows short excerpts with the source named. A permission to pass on whole chapters was not found; its copyright page could not be read by the program used. Either ask the IPCC secretariat or move the files out. P04 did not remove them, because history would keep them anyway.
2. **NDC 3.0 and ECR 2023:** may they be stored and quoted? No reuse terms are printed in them. Then a person approves the source and questions about it are evaluated before it is switched on.
3. **ECR 2023 has an old Bangla font.** Its text layer is unreadable, so it needs OCR and a check by a person before any sentence is quoted.
4. **GHG Protocol:** the site terms of February 2023 forbid copying and passing on. A licensed copy has to come from the owner and stays outside the repository.
5. **Four summaries written by an AI agent** are used only in the demonstration and marked "unchecked summary". They named licences that nothing supports, for example CC-BY for GHG Protocol texts. P04 corrected this. The summary of the GHG Protocol still repeats short definitions almost word for word; decide whether it stays.

## Sources

[UNFCCC, NDC 3.0](https://unfccc.int/sites/default/files/2025-09/Bangladesh%20Third%20Nationally%20Determined%20Contribution%20%28NDC%203.0%29.pdf) ·
[UNFCCC, NDC 2021](https://unfccc.int/sites/default/files/NDC/2022-06/NDC_submission_20210826revised.pdf) ·
[Bangladesh Government Press, gazette of 5 March 2023](http://www.dpp.gov.bd/upload_file/gazettes/47999_44880.pdf) ·
[Department of Environment, grid factor](https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-doe/2024/12/ea2411221c1f4ff49805bb7ac39c66fa.pdf) ·
[GHG Protocol terms](https://ghgprotocol.org/terms-use) ·
[GHG Protocol consultations](https://ghgprotocol.org/ghg-protocol-public-consultations)
