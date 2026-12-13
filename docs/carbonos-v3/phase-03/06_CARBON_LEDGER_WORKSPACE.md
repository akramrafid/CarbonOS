# 06 — Carbon Ledger Workspace

Commit `96dec65`.

* **Record drawer** — facts, evidence reference, the calculation engine's own line (formula string
  `quantity × factor × inclusion share = kgCO2e`, factor id and version, method, uncertainty) and audit events.
* **Nothing is recalculated in the browser.** When a record is not in the latest run, the drawer states why:
  period not calculated, not approved, approved after the run, excluded, or blocked by an exception.
* Audit history is shown to reviewers only, matching the API's own permission.
* Search and sort are labelled page-only (server filters still query the period); quantity sorting never ranks
  different units against each other; a legend explains each status.
* The latest-run lookup is shared with the Command Center.

Authoritative calculation and approval behaviour is unchanged: the create, approve and calculate endpoints, the
dual-control rules and locked-period immutability are the existing server code, covered by
`test_esg_ledger.py`, `test_esg_approval_separation.py`, `test_esg_restatement.py` (doc 18/19).
