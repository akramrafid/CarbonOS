# 00 — Phase 02 Executive Summary

**Branch:** `upgrade/carbonos-v3-phase-02` (from `main` `23a7eb3`, which contains the approved 01C commit `e2c6fd0`).

CarbonOS now has a flagship public site built on the "planetary intelligence meets editorial enterprise precision"
direction: an Earth-to-Bangladesh hero drawn from public-domain Natural Earth data, a working nine-stage bill-to-carbon
demonstration whose arithmetic is pinned to the Python accounting engine by tests, four platform pillars with honest
per-capability status, a static Bangladesh atlas preview, a tour of real product screenshots, industry workflows
(`/solutions`), a methodology and trust section, and an honest pilot request (`/pilot`) that sends nothing.

Key facts:

- The reported Phase 01C homepage performance could not be reproduced (Lighthouse recorded no LCP on most runs).
  Phase 02 homepage: desktop **100** (LCP 516 ms), mobile 4G **96** (LCP 2,262 ms), CLS ≤ 0.013 (medians of 3).
- axe-core: 0 violations on 10 public routes × 2 themes.
- Removed unsupported claims and a fake-success contact modal; no contact address, price, customer or endorsement is
  invented. The owner-restored sector profiles were neutralised to illustrative archetypes at the owner's request.
- Fixed main's failing `frontend-quality` check and the CI failure introduced by the new pixel-inspect route (in the
  test filter, narrowly).
- The Phase 01C "flaky" E2E failure was reproduced and fixed at the root (test time budget under load).

Documents 01–17 in this folder describe the evidence; 16 gives the classification.
