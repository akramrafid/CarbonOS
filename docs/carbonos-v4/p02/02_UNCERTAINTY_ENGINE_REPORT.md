# 02. Uncertainty

Code: [`uncertainty.py`](../../../inference/esg_rag/uncertainty.py). Model `carbonos-uncertainty-2`, part of methodology `carbonos-ghg-scope12-1.5`.

## What was wrong

Up to methodology 1.4 every line of a report was treated as a separate error. If twelve monthly bills use one emission factor with ±10 %, the factor is wrong by the same amount in all twelve. The errors do not cancel. CarbonOS reported ±2.9 %. The correct figure is **±10 %**.

## The effect on the demonstration

The totals are identical to the last digit. Only the ± changes.

| Fictional Shapla Textiles, FY 2024-25 | Total, 1.4 and 1.5 | ± in 1.4 | ± in 1.5 |
|---|---|---|---|
| Scope 1 | 4,053,888.250377 kg CO2e | 1.14 % | **4.22 %** |
| Scope 2, location-based | 4,214,112.000000 kg CO2e | 3.42 % | **15.01 %** |

## The rule

Every line names its sources of error. For each source and line, the effect in kg is

    e = emissions of the line x half-width in % / 100

1. Effects of the **same** source are added: `E = sum of e`.
2. **Different** sources are combined with their correlation `r`:

       U^2 = sum of E_s^2 + 2 x sum of r_st x E_s x E_t

3. `r` is 0 unless an approved factor states another value, with a reason.

This is the law of propagation of uncertainty (JCGM 100:2008 "GUM", equations 13 to 16). Without shared sources it is Approach 1 of the IPCC 2006 Guidelines (Volume 1, Chapter 3).

All half-widths are 95 % intervals. The central total never moves, and nothing in the calculation is random.

## What counts as one source

| Source | Shared by |
|---|---|
| One activity record | Its monthly parts, its Scope 2 lines, and its Category 3 lines |
| One gas of one factor family | All lines that use the family, in any version |
| One heating-value certificate | All gas records that use it |
| One contractual instrument | All kWh it covers |
| The equipment register of one record | Charge at the start and at the end: for a unit in service all year it cancels |
| One typed-in Scope 3 factor | Records with the same factor and source |

Exact by assumption: global warming potentials, unit conversions, reporting shares. The report prints these assumptions.

## Unknown stays unknown

| Status | Meaning |
|---|---|
| `KNOWN` | Every source has a stated half-width |
| `UNKNOWN` | At least one has none. No ± is given. The known part is shown as "at least", the missing sources are named, and the share of emissions that is covered is shown |
| `NOT_APPLICABLE` | The total is zero |

A half-width that is negative, above 1000 % or not a number is refused. It never becomes zero.

## Analytical or Monte Carlo?

Both were implemented and compared. The simulation uses 40,000 draws with a fixed seed, in [`reference.py`](../../../tests/validation/reference.py).

| Case | Analytical | Monte Carlo |
|---|---|---|
| Twelve bills, one factor with 10 % | 10.00 % | 10.01 % |
| The same, and 2 % on each bill | 10.02 % | 10.03 % |
| Two factors with 10 %, independent | 7.07 % | 7.07 % |
| Correlation 0.5 | 8.66 % | 8.65 % |
| Correlation 1 | 10.00 % | 9.98 % |
| Diesel with three gases | 3.61 % | 3.60 % |
| Cooling gas balance | 6.60 % | 6.61 % |
| Very uncertain: 30 % and 100 % | 104.4 % | 105.5 % |

**Decision: analytical.** Up to about 30 % the two agree within the noise of the simulation. The analytical result is exact, repeatable and can be checked by hand. A locked report can be recalculated years later without storing random numbers. Monte Carlo remains as a check in the tests.

Above 100 % a symmetric interval would include negative emissions. The interval is then log-normal with the same mean and variance, as the IPCC describes in section 3.7.3.

## Required cases

| Case from the brief | Expected | Result | Test |
|---|---|---|---|
| 12 months, one 10 % factor | 10 % | 10.00 % | `U01`, `test_twelve_months_with_one_factor` |
| Independent activity data and a common factor | 10.0167 % | 10.02 % | `U02` |
| Two independent factors | 7.0711 % | 7.07 % | `U03` |
| Fully correlated | 10 % | 10.00 % | `U04` |
| Partly correlated | 8.6603 % | 8.66 % | `U05` |
| Records with zero emissions | No effect | No effect | `test_esg_p02_engines` |
| Negative or invalid input | Refused | Refused, 422 | `test_impossible_uncertainty_is_refused` |
| One scope without uncertainty | `UNKNOWN` | `UNKNOWN` | `test_unknown_uncertainty_reaches_the_report_as_unknown` |
| Mixed units, mixed GWP | Blocked | Blocked | `test_factor_of_another_gwp_basis_blocks` |

## Limits

- The default half-widths for data quality (2, 2, 15 and 30 %) are CarbonOS settings informed by the IPCC, not IPCC values. A value stated on the record replaces them.
- Different factors are taken as independent unless a person states a correlation with evidence. CarbonOS cannot find correlations.
- For an uneven IPCC range the larger half is used. That can make the range too wide, never too narrow.
- Replacing a cooling unit with another of the same charge cancels as if it were the same unit. This needs the charge of each unit to correct.
- The IPCC website refused automated downloads in this phase. The rules come from a copy whose checksum is in the [methodology](../../esg/ACCOUNTING_METHODOLOGY.md); section 3.7.3 was checked against the [public text](https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/1_Volume1/V1_3_Ch3_Uncertainties.pdf).
