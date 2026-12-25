# 09. Review of VM0047

Read by the author of the software, not by a carbon methodology specialist. CarbonOS has no approval from Verra.

| Document | State on 25 December 2026 | Used |
|---|---|---|
| **VM0047 v1.1**, Afforestation, Reforestation and Revegetation | In force since 14 May 2025 | Appendix 1, as a comparison of an index |
| VM0047 v1.2 | **Proposal.** Consultation 17 December 2026 to 29 January 2027 | **No.** If somebody chooses it, the step "methodology" stays open |

Hash of the text that was read: `2fdccb97…de3d` ([manifest](evidence/source-manifest.json)). The text is not in the repository.

## What it asks for, and what exists

| Requirement | In CarbonOS |
|---|---|
| Project plots of 0.01 to 10 ha, at least 75 % inside the project, at least 30 | Number is checked. Size and share inside are not checked: the user provides the table |
| Comparison plots from the same area, region, ownership and programme, at most 100 km | Checked from the table |
| Data of 30 m resolution or finer | Landsat 30 m, Sentinel-2 10 m |
| An index of standing trees with a tested link to biomass | **Missing.** NDVI stands in for it, its link was not measured |
| Three or more dates before the start | Checked |
| Matching, weights, balance, benchmark | Implemented |
| **Field measurement of the trees** | Records can be collected. No real ones exist |
| Uncertainty deduction, at least 10 % where it applies | Not calculated, because there is no quantity to deduct from |
| Leakage (module VMD0054) | A document is asked for. Nothing is calculated |
| Permanence and risk buffer | A document is asked for |
| Independent validation and verification | Outside CarbonOS |
| Not for wetlands alone, not for managed forests | A mangrove or wetland site with VM0047 gets the answer "not for this land" |

## Result

**No project can reach a credit with CarbonOS.** The list of 13 steps ends with two that lie outside the software. The answer of the service has no path that returns an amount ([13](13_DMRV_EVIDENCE_AND_PROVENANCE.md)).

## To do when v1.2 is adopted

1. Read the adopted text, not the proposal.
2. Enter it as a new version. Results made under 1.1 keep their version.
3. Repeat the test without a project ([08](08_CONTROL_MATCHING_AND_COUNTERFACTUALS.md)).
