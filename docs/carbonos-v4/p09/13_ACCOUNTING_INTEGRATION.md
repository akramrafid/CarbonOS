# 13. Meters and the ledger

**Bills stay the source.** Emissions change only through the ledger of P02, with its factors, its second person and its locks. `accounting.py`, `uncertainty.py`, `energy.py`, `base_year.py`, `scope3.py` and `replay.py` are unchanged.

| Way | Rule |
|---|---|
| Simulated reading to ledger | **Impossible.** Refused by the service and by the database |
| Meter beside a bill | Both are shown with the difference. Neither changes the other |
| Draft from a meter, for days without a bill | Only from a physical, calibrated meter at the connection to the supplier, with **every** hour of the days covered. A gap is not filled. A second person approves |
| Meter behind another meter | Refused for the same days, even if a person states that it is a connection of its own, when the approved wiring says otherwise |
| Two meters at one facility and the same days | Refused, as since [06](06_R00_OLD_FAULTS_CORRECTED.md) |

Because real devices are closed, nobody can make such a draft today. It exists as an address of the service (`POST /api/esg/meters/points/{id}/draft`) and in tests with invented "physical" devices that were written straight into the test database. **There is no button for it.** The page explains the rule instead.

## Meter and bill

| Verdict | When |
|---|---|
| Agrees, or differs | Difference inside or outside the uncertainty of both, at least 99 % covered, meter calibrated |
| No judgement | Uncertainty of meter or bill is not known. Both figures are shown |
| Not comparable | Less than 99 % covered |

Bills do not state the accuracy class of the supplier's meter. So in practice the answer will usually be **"no judgement"** until a person enters it for the record. No tolerance was invented.

## Evidence that nothing else changed

| Check | Result |
|---|---|
| Totals, hashes and locked reports before and after migrations 0023 to 0025 | Equal, on both databases |
| Bill 12,000 kWh and a meter behind it with 5,000 kWh | 6,000 kg, not 8,500 kg |
| All tests of P02 to P08 | [21](21_REGRESSION_AND_CI.md) |

Reductions, avoided emissions and credits are not calculated from readings anywhere.
