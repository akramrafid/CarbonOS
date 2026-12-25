# 11. Independent check of the numbers

**Status: internally verified and independently implemented—not externally assured.**

## Three kinds of check

| Check | Shares code with CarbonOS? | Where |
|---|---|---|
| Second program with a different method | No | [`reference.py`](../../../tests/validation/reference.py), [`cases.json`](../../../tests/validation/cases.json) |
| Separate calculation of the demonstration | No | [`independent_totals.py`](../../../scripts/demo/independent_totals.py) |
| Whole results worked out by hand | No; the working stands beside each figure | `test_esg_p02_contracts`, `test_esg_p02_accounting_contract` |

The second program uses only the Python standard library. It uses exact fractions instead of decimals, a full covariance matrix with numerical derivatives instead of added effects, and a simulation as a third way. A test checks that it imports nothing from CarbonOS.

## The 18 cases

Inputs, equations, expected values, tolerances and sources are in `cases.json`. Output: [`reference-output.txt`](evidence/validation/reference-output.txt).

| Case | What it checks | Source |
|---|---|---|
| U01–U05 | Shared, independent and correlated factors | Hand calculation from the GUM, equation 13 |
| U06 | Ten resistors and one standard | **Published**: GUM, 5.2.2 |
| U07, U08 | Gases of diesel; cooling gas balance | Hand calculation |
| U09 | Very large uncertainty | Hand calculation, exact variance |
| E01–E03 | Energy balance | P02 brief; GRI 302-1; hand calculation |
| B01, B02 | Purchase and sale of a site | **Published**: Corporate Standard, Figures 6 and 7 |
| B03–B05 | Cumulative, opposite and stepwise changes | Rule of chapter 5; hand calculation |
| O01 | Three ways to draw the boundary | **Published**: Corporate Standard, chapter 3, Table 2 |
| S01 | Category 3 of "Company A" | **Published**: Scope 3 Technical Guidance, Example 3.1 |
| S02 | Shares and categories | Hand calculation |

All agree. Exact values agree to 0.000001 or better. Percentages from CarbonOS are compared at their printed precision of two decimals; simulations within 1.5 % of the value.

## A disagreement, and what it showed

The separate calculation of the demonstration gave ±4.2347 % for Scope 1. CarbonOS gave 4.24 %. **CarbonOS was wrong**: it counted the nameplate charge of a cooling unit as two independent errors, although it is one entry read at the start and at the end of the year. Corrected in `57d6cff`. All four stages of the demonstration now agree.

## Life of a factor and base-year states

These are rules, not sums. Every permitted step and the refused ones are tested through the API, and the database refuses forbidden changes by itself. See [06](06_FACTOR_GOVERNANCE_REPORT.md) and [04](04_BASE_YEAR_AND_OWNERSHIP_REPORT.md).

## What this does not prove

- All three checks were written in the same project. They find programming errors. They would not find a standard that was misread twice in the same way.
- In case O01 the 1,000 t for each operation are our assumption; the shares are published.
- No verifier, university or authority has looked at it.
- A second person should calculate the expected totals of the demonstration. That is still open from P01.

## Sources

| Document | SHA-256 of the copy that was read |
|---|---|
| JCGM 100:2008 (GUM) | `41bbf068fbc0d7986c98691b2d1af6680cb3044f6a1a89b3560933ed9ef9626c` |
| GHG Protocol Corporate Standard, revised edition | `cfcda4dd20a0b0936b30e5e5c7c635c26efdfa770d29c1004f549bf082c0fe3c` |
| Corporate Value Chain (Scope 3) Standard | `c748e35216aedd90fff3dc580b233f37cbaf9e6cefd211c88e92965bded54b91` |
| Technical Guidance for Calculating Scope 3 Emissions | `d231248e0d64a9b500164ca45bba1509020e54de813a9fb97439d5ee02265432` |
| IPCC 2006, Volume 1, Chapter 3 | in the [methodology](../../esg/ACCOUNTING_METHODOLOGY.md) |
