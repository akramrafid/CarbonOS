# 12. Biochar and solar: corrections

## Biochar

**Before:** a form with a few numbers returned tonnes of CO₂ removed. **Now no form in CarbonOS returns a removal.**

Methodology read: VM0044 v1.2, in force since 27 June 2025. The record of a batch asks for 18 facts:

| Group | Facts |
|---|---|
| Material | Kind, whether it is waste, wet mass, moisture |
| Production | Method, temperature, whether gases are burned, energy used, date |
| Product | Dry mass, organic carbon, hydrogen to carbon, laboratory |
| Use | Distance, mass, date and place of use |
| Method | Boundary of the life cycle |

| Answer | When |
|---|---|
| Not eligible | The material is not waste; hydrogen to carbon above 0.7; used after more than a year; more char than dry material; more used than made |
| Insufficient evidence | Something is missing. The list names it |
| Ready for a specialist | Everything is there. **Still no tonnes** |

A satellite image cannot supply any of the 18 facts. The old calculation route for a batch answers with the same list and the reason why no figure is given.

## Solar

| Term | In CarbonOS |
|---|---|
| Roof area from a map | A first look. Not a yield |
| Possible yield | Estimate in the Studio of P06, marked as planning |
| **Metered generation** | Metered energy in kWh. **No "emission reduction" any more** |
| Own use and feed-in | Energy balance of P02 |
| Certificates | Contractual instruments of P02 |
| Effect on Scope 2 | Only through the ledger |

Avoided electricity is counted once: in the plan of P06 before the investment, and in lower purchased electricity in the ledger afterwards. The old solar module no longer adds a third figure. The calculation of P06 was not changed.

## Tests

`test_dmrv_biochar.py`, `test_dmrv_grouped_solar.py`, and `test_rice_and_biochar_give_lists_and_no_tonnes` in [test_esg_p08_geo.py](../../../tests/test_esg_p08_geo.py).
