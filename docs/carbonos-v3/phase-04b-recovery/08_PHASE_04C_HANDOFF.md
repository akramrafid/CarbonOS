# 08 — Phase 04C handoff (plan only; nothing here is implemented or claimed)

## Preconditions before 04C starts (owner decisions)

1. **Owner review of this recovery.** Answer readiness was **not promoted** (doc 07). The decision is whether
   verified-cell numeric answers may remain enabled as advisory, review-required output, or must be switched to
   source-only.
2. **Phase 04B-R2 carry-over**, to be evaluated on a **new** independent held-out set because the 04B-R set is now
   disclosed:
   - Bangla-script entity anchors through a transliteration or gazetteer layer;
   - edition matching against document `edition` metadata;
   - plural-tolerant numeric intent;
   - footnote-stated units;
   - precomputed table cells at ingestion, to remove the ~200 MiB first-parse spike;
   - an independent second labeller.
3. **External prerequisites**, unchanged and still blocking production:
   - the four official PDFs (NDC 2021, ECR 2023 gazette, GHG Protocol Corporate and Scope 2);
   - real utility bills;
   - an approved Bangladesh grid factor and a second approver;
   - licensed corpus rights;
   - hosting memory recovery (R2 needs about 4 GiB; sparse 512 MiB–1 GiB);
   - external EO and provider credentials;
   - WORM storage;
   - malware scanning;
   - database role separation;
   - real Safari and screen-reader testing;
   - field RUM;
   - branding, domain and legal decisions.

   Public availability of a document is not permission to redistribute or process it.

## Proposed 04C scope: forecasting and anomaly detection, read-only

| Topic | Plan |
| :--- | :--- |
| Data | Per-tenant monthly activity series from locked periods only. Separate real data from labelled synthetic demo series, and record provenance per series |
| Evaluation | Chronological, rolling-origin backtesting with expanding windows. The test origin always comes after the training data; no shuffling |
| Leakage control | Features computed only from data available at each origin. No restated or locked-later values used early. No cross-tenant pooling without explicit opt-in; hash-check the splits |
| Baselines | Seasonal naive (same month last year) and last value. Any model must beat seasonal naive on MASE across the same origins to be reported |
| Uncertainty | Calibrated prediction intervals (conformal or quantile), with empirical coverage reported per horizon. Intervals are never shown as guarantees |
| Anomaly detection | Robust z-score or seasonal-decomposition residuals on activity data. Evaluated on synthetic injected anomalies (labelled synthetic) and, separately, on any real reviewed anomalies. Precision and recall are reported separately for the two |
| Product surface | Read-only recommendations ("review this bill: consumption 3.1σ above seasonal norm") that link to Evidence Vault and Ledger records. No automatic edits, approvals or factor changes |
| Out of scope until approved | External LLM narration, paid APIs, new hosting, model training beyond lightweight statistical baselines |

No forecasting results exist yet. None are claimed.
