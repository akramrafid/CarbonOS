# 08 — Emission Factor and Methodology Governance

Commit `54fe16a`.

* Register shows effective period, source (document, table, page, file hash), provenance class, uncertainty, and
  approval state with approver and date; filters by approval state and activity.
* Authors see that a second administrator must approve their draft; **synthetic factors can never be approved**.
* **Bangladesh grid-average electricity factor** status card: approved (published source), awaiting approval, or
  missing — an unapproved or synthetic value is never shown as usable, and location-based Scope 2 reports
  `MISSING_FACTOR` until one is approved. This remains an **external blocker**: no official, licensed grid factor
  has been approved (doc 18).
* Platform reference factors are read-only. The create form and the dual-control approve call are unchanged
  (`test_esg_factor_provenance.py`, `test_esg_approval_separation.py`, `test_bd_grid_promotion.py`).
