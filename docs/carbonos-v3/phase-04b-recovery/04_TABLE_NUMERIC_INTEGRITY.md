# 04 — Table and numeric integrity (Phase 04B-R, Gate D)

## Representation (`inference/esg_rag/table_cells.py`)

The authority for a number is the **ruled cell in the pinned PDF**, not a caption, an adjacent text line, or
whitespace-guessed columns.

- **Integrity.** PDF bytes must match the manifest SHA-256 before parsing. A mismatch or a malformed PDF yields no
  tables (fail closed).
- **Cell boundaries.** pdfplumber's ruled-line table detection supplies them from lines drawn in the PDF, so
  thin-space thousand groups ("101 000") stay inside one cell.
- **Headers.** The header path for a numeric column is every header cell whose bounding box covers the column centre.
  Merged headers resolve geometrically, for example `Effective CO2 emission factor (kg/TJ) / 95% confidence interval /
  Lower`.
- **Units.** They come only from the header path or the caption, for example "(kg of greenhouse gas per TJ …)".
  Interval bounds inherit the unit of the value they bound. GWP and oxidation-factor columns are dimensionless.
  **A unit stated only in a footnote stays unresolved**, as in Tables 2.13 and 2.14.
- **Rows.** Each row records its section (e.g. "Natural Gas"), its technology group and its specific label.
  - Horizontally merged label cells never inherit the row above. A test pins the fixed bug where "Coal Tar" took the
    label "Gas Coke".
  - Rotated group labels, which come out reversed, are never used as keys.
- **Cell fields:** raw text, IPCC revision flag (`r` = revised and `n` = new relative to the 1996 Guidelines, defined
  in the table notes), Decimal value or range, bounding box, page, table id, file SHA-256.
- **Missing and unparsed values.** NA, "-" and blank are **explicit missing values**. A malformed number such as
  "1. 5" is left unparsed (`text`), never repaired.
- **Plausibility check.** Each default/lower/upper triple must satisfy lower ≤ default ≤ upper, or the row's cells
  are marked unverifiable.
- **Demo tables.** Demo markdown pipe tables are parsed only from authorized demo chunks and are labelled `demo`.

Verified numeric tables in scope:

- Tables 1.2, 1.3 and 1.4, including continuation pages;
- Tables 2.2–2.11;
- Tables 2.13–2.15.

Not treated as numeric:

- Tables 1.1 and 2.1, which are definitions only;
- Table 2.12, whose stacked rows collapse into one ruled cell, so its structure is unverifiable.

## Lookup

`resolve()` answers only when **one row and a definite column set with a known unit** match.

**Row matching**

- All of the row label's words must be in the question: the head phrase for long descriptive labels, with size
  qualifiers such as "3MW" optional.
- Bengali numerals and the existing EN/BN glossary are used.
- A query compound such as "hydrogen-fired" never matches a different compound ("Gas-Fired").
- An acronym that abbreviates a row ("IGCC") counts as present.

**Column matching**

- A gas or quantity named in the question must appear in the column header ("CO2", "NCV", "carbon content",
  "Surveys / Less developed").
- An exception: a gas that names a row ("Methane" in a GWP table) is treated as the row, not as a column requirement.

**Outcomes**

| Outcome | Behaviour |
| :--- | :--- |
| `resolved` | One claim per cell. `entailment_method="verified_table_cell"`, with `TableCellEvidence` provenance. Each claim is cited to an authorized chunk on the same page that prints both the row and the value, and must pass the same server-side citation and verbatim-number validation. A cell that cannot be cited is dropped, never shown |
| Same row in several tables, **identical** values (e.g. CO₂ for Gas/Diesel Oil in Tables 1.4 and 2.2–2.5) | Quotes the first table and notes that the others agree |
| `ambiguous` | Different values across tables or rows. Asks for clarification and lists the candidates, without values |
| `missing_value` | The source prints NA, "-" or a blank. Abstains and says so; nothing is inferred from neighbouring rows |
| `unresolved` | No matching row, no unit, or an unparsed cell. Source excerpts are shown, each marked "numbers here are not a resolved answer". If a Latin-script entity is absent from a named verified table, the response refuses as `out_of_corpus` |

Nothing is converted, rounded or computed. Each claim's limitation says to approve any factor through Emission
Factor governance before ledger use. Lookups see only documents already present in the caller's authorized hits.
Tenant uploads never produce verified cells: a test shows a tenant-uploaded fake "TABLE 1.2" with "Lignite 99.9" is
never quoted.

## Results

### Original 04B numeric misses (disclosed test, regression)

| Case | 04B | Now |
| :--- | :--- | :--- |
| T-IPCC-EN-07 Lignite NCV | Wrong row | **Verified cells** 11.9 / 5.50 / 21.6 TJ/Gg |
| T-IPCC-EN-11 Lignite CO₂ EF | Wrong row | **Verified cells** 101 000 / 90 900 / 115 000 kg/TJ |
| T-IPCC-BN-01 Ethane NCV | Wrong row | **Verified cell** 46.4 TJ/Gg |
| T-IPCC-BN-11 Ethane CO₂ EF | Wrong row | **Verified cell** 61 600 kg/TJ |
| T-IPCC-EN-21 NGCC amine capture | Wrong row | Source-only; no number asserted |
| T-IPCC-BN-22 Electricity + H₂ | Wrong row | Clarification requested |

### Fresh held-out (47 numeric needs, single execution)

| Metric | Baseline (6c16819) | Frozen candidate (R2 = sparse) | Gate |
| :--- | ---: | ---: | :--- |
| Numeric answer coverage (verified cell asserted) | 0/47 | **39/47 = 0.830 [0.699, 0.911]** | ≥ 0.90 — **NOT MET** |
| Precision among answered (table, page, row, column, value, unit all correct) | — | **39/39 = 1.000 [0.910, 1.000]** | ≥ 0.95 — met |
| Joint correctly answered | 0/47 | 39/47 | Reported |
| Confident unsupported numeric assertions | 0 | **1** | = 0 — **NOT MET** |
| Legacy substring metric (continuity only) | 40/47 | 45/47 | Not a correctness metric |

Every verified number on the held-out split was correct, so there were no wrong rows, columns, units or values. The
gate misses come from coverage and from one edition error.

**The one unsupported assertion.** H-UNA-EN-13 asked for the CO₂ factor in the *1996 Revised Guidelines*. The
system quoted the correct 2006 Table 2.2 cell (56 100 kg/TJ) and showed the 1996-vs-2006 edition notice, but it
should have refused. Edition matching was not implemented (doc 03).

**Eight numeric needs stayed source-only:**

- two units given only in a footnote (Tables 2.13 and 2.14);
- two Bangla-only fuel names ("পিট", and Sub-Bituminous in Table 2.3);
- two Table 1.4 Bangla questions where row or column mapping failed;
- one plural "efficiencies";
- one Table 1.4 "Gas Coke" row.

All eight returned excerpts marked unresolved, not a number.

## Gate D verdict

Table interpretation is verified and precise, with 39/39 answered numbers correct. The fresh coverage and
zero-unsupported gates are not met.

**Numeric answering is not promoted.** It stays advisory, review-required, and shown only with full cell provenance.
Unresolved paths remain source-only.
