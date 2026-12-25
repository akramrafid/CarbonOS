# 12. Phase P01 specification: truth, safety and demo reliability

**Goal:** anyone can open any page and find nothing false, the critical defects are closed, and the core demonstration works every time, including offline.

**Not in P01:** new engines, visual redesign, uncertainty and energy corrections (P02), and the CBAM or baseline rebuild. P01 withdraws unsafe outputs; later phases replace them.

## 1. Before starting

| # | Requirement | Owner |
|---|---|---|
| 1 | P00 reviewed, and the architecture decisions in [06](06_ENTERPRISE_ARCHITECTURE.md) accepted or changed | Repository owner |
| 2 | Exposed keys rotated | Key holder |
| 3 | `main` protected: pull request, one review, CI passing | Repository administrator |
| 4 | Decision on the 04B recovery branch. **Recommended:** merge its code after review with its candidate left switched off, and keep its "not promoted" status | Repository owner |
| 5 | Decision on PR 2. **Recommended:** close it and keep the branch, because it is 234 commits behind | Repository owner |
| 6 | Hosting for an always-on ESG service | Repository owner |

Items 1, 4 and 5 block the start. Items 2, 3 and 6 block the P01 gate.

**Branch:** `upgrade/carbonos-v4-p01`, from the `main` commit that results from items 4 and 5.

## 2. Work packages

Each package is one reviewable pull request into the phase branch. Write the failing test first.

### WP1. Remove false claims (C-06, H-06, H-07, M-09 to M-15)
- Rewrite How It Works around the bill-to-ledger flow.
- Remove `/platform/impact`, `/platform/ai-detection`, `/platform/marketplace` and the farmer earnings pages from navigation. Each shows a prototype notice on direct visit, and no invented totals.
- Delete the attestation text, the assurance wording, the invented DoE and JCM references, and the "AAA" rating.
- Delete the DuckDB labels, latency, cache and tier fields. Hash inputs and results only.
- Correct the labels for uncertainty, biomass model, deforestation screening and "VM0047-compliant".
- Rewrite the README from the verified facts.
- Add `scripts/check_claims.mjs` to CI: banned phrases across `src`, `inference`, `backend` and README, with a short reviewed exceptions list.

**Accept:** the check finds nothing outside the exceptions; test I-01 passes on every route in both languages; the same input gives the same hash.

### WP2. Withdraw unsafe outputs (C-01, C-02, H-08 to H-10)
- The CBAM endpoint returns 410 with a plain reason; remove it from the interface, offline handler and marketing.
- Baseline responses drop every creditable field and require `data_origin`. Add a migration that stores origin and marks existing rows `unknown`.
- Registry export fails when pool data is missing. No default splits or uncertainty.
- Unknown crop labels return "not identified".
- Remove the assumed registry URL and hard-coded "intact" values; report `not_checked`.

**Accept:** I-08 and I-09 pass; no API response contains `net_creditable`; a project with missing pools gets a clear error.

### WP3. Ledger integrity (C-03 to C-05, H-03, H-04)
- Add dated ownership to `_input_hash`, and recompute the hash inside the lock transaction.
- Refuse to lock while Scope 3 records are pending. Allow an exclusion with a written reason that appears in the report.
- Apply ownership by activity date. An activity that spans a change must be split; the system does not guess a share.
- Require two people for restatement by default.
- Add triggers for PostgreSQL and SQLite that reject UPDATE and DELETE on audit and snapshot tables, plus a hash chain for each organisation.
- Raise the method version to 1.4 for the ownership rule. Snapshots already locked remain unchanged and reproducible under 1.3.

**Accept:** L1 to L5 become passing regression tests with the correct result; the chain check detects a changed row; all 415 tests pass on both databases; the mutation score is 80% or higher.

### WP4. Security (C-07, C-08, H-01, H-12, H-13)
- Filter the Django journal by owner and tenant. Add a cross-user test for every list and detail endpoint.
- Upgrade FastAPI, Starlette, python-multipart, Pillow, chromadb and orjson. Lock Python versions.
- Redact the quoted keys. Add secret scanning and `pip-audit` to CI.
- Move the four dMRV routers and the combined service to the ESG service's identity check.
- Require a session on the satellite pixel route, with a rate limit and cache.

**Accept:** no known high or critical Python or npm vulnerability; a forged role claim gets 403; the cross-user tests pass; the scan of the current tree is clean.

### WP5. Demo tenant and reliability (C-09, H-17)
- Build the "Shapla Textiles (fictional)" fixture from [07](07_PM_PRESENTATION_DEMO_BLUEPRINT.md) as versioned files with a checksum.
- Prepare expected totals in an independent spreadsheet, by a person other than the fixture's author.
- Provide one command that starts the web app and ESG service offline, and one that resets the data.
- Replace the browser offline handler's arithmetic with calls to the local service. With no service, show the offline state and no figures.
- Deploy the ESG-only image for the hosted demo, with an hourly check. **Deployment needs the owner's explicit approval.**

**Accept:** D-01 to D-07, D-13 to D-15 and F-01 to F-06 and F-08 pass; ten consecutive rehearsals succeed, five of them offline.

### WP6. Access and basic quality (H-11, H-15, H-16, M-07, M-08, M-16, M-17)
- Persist the language choice and set the page language on the server.
- Add missing labels; fix contrast, target sizes and keyboard-reachable scroll areas.
- Remove or relabel the browser calculators listed in [01](01_FULL_SYSTEM_AUDIT.md), section 6. The server is the only source of ledger figures.
- Fix hydration errors, and the layout shift on the SaaS dashboard.
- Reduce the overview to one banner.
- Complete Bangla on the demo path.
- Make dMRV tests write to a temporary folder, and add the missing test dependency.

**Accept:** axe is clean on every route in both themes; language survives a reload on every route; no hydration error; layout shift 0.1 or less; `git status` is clean after the full test run.

## 3. Order

```mermaid
flowchart LR
  S[Owner decisions] --> W1[WP1 Claims]
  S --> W2[WP2 Unsafe outputs]
  S --> W4[WP4 Security]
  W4 --> W3[WP3 Ledger]
  W1 --> W6[WP6 Access and quality]
  W2 --> W6
  W3 --> W5[WP5 Demo]
  W6 --> W5
  W5 --> G[P01 gate]
```

WP4 goes before WP3 so the framework upgrade does not collide with ledger changes.

## 4. P01 gate

**PASS** needs all of these:

- [ ] C-01 to C-09 closed, each with a linked test or evidence
- [ ] All existing suites pass on SQLite and PostgreSQL, with skips explained
- [ ] Claims, secret and dependency checks run in CI and pass
- [ ] Demo tests listed in WP5 pass, with the rehearsal record filled in
- [ ] axe clean, and the demo path completed by keyboard in both languages
- [ ] A fluent reviewer has approved the Bangla on the demo path
- [ ] Keys rotated and `main` protected
- [ ] Acceptance report with exact commits, CI links, failures and limitations

**CONDITIONAL PASS:** only hosting (item 6) is missing, and the offline demo passes every test.

**FAIL:** any false public claim, wrong locked total or cross-tenant read remains.

## 5. Rollback

Each package reverts on its own. The migrations in WP2 and WP3 only add columns, tables and triggers, and are tested up and down on a copy of a database that contains locked periods. No historical snapshot is rewritten.
