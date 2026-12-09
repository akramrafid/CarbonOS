# 06 — Interactive Bill-to-Carbon Pipeline

## 1. What it is

A keyboard-operable explanation of what CarbonOS does with one electricity bill, from upload to reporting preparation.
It runs in the browser, sends nothing and writes nothing to any ledger. Files: `src/lib/marketing/billToCarbon.js`,
`BillToCarbonDemo.jsx`, `DemoInvoice.jsx`, `DemoStageDetail.jsx`.

## 2. Data: reused, not invented

`buildBillDemo()` reads the existing workspace demo fixture (`src/lib/esgDemoFixtures.js`):

| Item | Value |
| :--- | :--- |
| Activity | `act-demo-1`, electricity, 32500.0000 kWh, 2024-10-01 → 2024-10-31 |
| Facility | Savar Spinning Unit 1 [SAMPLE DATA], BD-NATIONAL-GRID, operational control |
| Factor | `fac-f-1` v1, 0.634000 kgCO2e/kWh, grid_average, AR6, source **"DEMO PLACEHOLDER (not a published factor)"** |

The invoice around it is fictional and says so ("Sample Grid Utility Co. (fictional)", "Sample Spinning Mills Ltd.
(fictional)", `DEMO-INV-2024-10-0001`, readings 418,200 → 450,700 kWh, no tariff or amount, "DEMO" watermark). The
existing `public/sample_electricity_bill.pdf` was not used because it names a real organisation.

## 3. Arithmetic: the engine's, verified

`calculateFactorLine()` multiplies decimal strings exactly with `BigInt` and rounds like `esg_rag/accounting.py`
(kg 6 places, tonnes 3 places, `ROUND_HALF_UP`), producing the engine's formula string:

```
32500.0000 kWh × 0.634000 kgCO2e/kWh × 1 share = 20605.000000 kgCO2e   →   20.605 tCO2e
```

The real engine returns **two** Scope 2 lines (location- and market-based) and a disclosed, non-blocking
`MARKET_FALLBACK_GRID_AVERAGE` exception; the demo shows exactly that.

| Test | Proves |
| :--- | :--- |
| `tests/test_esg_marketing_bill_demo.py` (found by CI's `test_esg*.py` discovery) | `accounting.calculate` on `tests/fixtures/marketing_bill_demo.json` yields the stored lines, formula, kg, tonnes and exception; with no factor the result blocks and no number exists |
| `tests/js/marketingBillDemo.test.mjs` | Browser arithmetic equals the same fixture; demo stays in sync with `esgDemoFixtures.js`; ROUND_HALF_UP incl. negatives; unit mismatch throws; provenance is `demo_fixture` / `not_verifiable` |

No accounting formula was modified.

## 4. Stages

| # | Stage | Shows | Backed by |
| :--- | :--- | :--- | :--- |
| 1 | Ingest | SHA-256 of the demo invoice text, computed with Web Crypto (and that the product hashes the uploaded bytes) | `bill_router.py` `document_sha256` |
| 2 | Preprocess | Text layer or 300 dpi render → deskew → denoise → binarise → Tesseract (ben + eng); one-shot scan line | `ocr_preprocess.py`, `bill_extract.py` |
| 3 | Extract | Field / value / source table; confidence only when OCR measured it | `bill_extract.py` |
| 4 | Evidence | Labelled boxes on consumption and period, page-relative coordinates | `bill_extract.py` bounding boxes |
| 5 | Review | Checks computed from the invoice (450,700 − 418,200 = 32,500), billing month, boundary; "Accepted by reviewer · demo"; preparer ≠ approver | `/bill-values/{id}/{action}`, `post_bill` refuses unconfirmed values |
| 6 | Factor | Factor id, value, kind, region, GWP basis, the DEMO PLACEHOLDER source, and a warning that no approved Bangladesh grid factor exists yet (`factors/bd_grid/README.md`: `BLOCKED`) | `select_factor`, `/factors/{id}/approve` |
| 7 | Calculate | Engine formula and 20.605 tCO₂e (Scope 2, location-based) | `factor_line` |
| 8 | Ledger | Location and market lines, the disclosure, lineage act → factor@v1 → `carbonos-ghg-scope12-1.3` → document | `calculate` |
| 9 | Report | GRI 305-2, IFRS S2 ¶29(a)(i)(2) with "references to be verified" and "not a compliance determination" | `disclosures_catalog.py` |

Section footer — **Verification boundary**: "Nothing in this pipeline is independent verification. OCR, AI assistance
and a successful calculation show that a number is traceable, not that it has been assured." Provenance uses the Phase
01C contract (`createProvenanceContract`, origin `demo_fixture`); the badge reads "Demonstration data".

## 5. Interaction and accessibility

- WAI-ARIA tabs with automatic activation (`useRovingTabs`, horizontal): Left/Right (wrap), Home, End; Up/Down left to
  page scrolling. The panel is a focusable `tabpanel` labelled by the selected tab.
- Previous/Next buttons (disabled at the ends) and a polite live region "Stage n of 9: title".
- Track scrolls horizontally below 1024 px; 9-column grid above.
- The invoice is paper (Editorial Ivory scoped) in both themes.
- Reduced motion: no stage fade, box scale or scan line.

E2E: 9 tabs, `DEMO_FIXTURE` badge, 64-hex digest, placeholder text, formula, 20.605, two ledger rows, disclosure code,
End / ArrowRight with focus, evidence box, boundary text.
