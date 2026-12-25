# 02. The library of measures and its sources

The library `carbonos-measures-1.0` holds **mechanisms, needed inputs and physical limits. It holds no price, no tariff and no typical saving.** So a missing value cannot be filled in silently. No outside engineer has reviewed it.

## The 23 entries

| Measure | Acts on | Needs from the site | Sources |
|---|---|---|---|
| LED lighting | Lighting | Share of lighting, saving | LBNL-3970E |
| Efficient motors | Motors | Share of motors, share replaced, old and new efficiency | DOE motor sheet 11 |
| Variable speed drives | Motors | Share driven, speed ratio, saving | DOE motor sheet 11 |
| Compressed air leaks | Compressed air | Share leaking, share repaired | DOE sourcebook, LBNL-3970E |
| Air conditioning | Air conditioning | Saving | LBNL-3970E |
| Rooftop solar | Supply | Capacity, yield, ageing, roof, connection, export, certificates | GHG Protocol Scope 2 |
| Power factor | The bill only | Avoided penalty | Arithmetic; **no emissions effect claimed** |
| Boiler tuning | Stack loss | Cut of the stack loss | DOE steam sheet 4 |
| Economizer | Stack loss | Heat recovered | DOE steam sheet 3 |
| New boiler | Stack and other losses | New losses | DOE steam sheet 4 |
| Insulation | Pipe loss | Cut of the loss | DOE steam sheet 2 |
| Steam traps | Trap loss | Cut of the loss | DOE steam sheet 1 |
| Condensate return | Condensate loss | Cut of the loss | DOE steam sheet 8, LBNL-3970E |
| Heat from waste water | Hot water | Share covered | LBNL-3970E |
| Solar heat | Hot water | Area, yield, roof | Energy balance only; no source for a yield |
| Heat pump | Hot water, electricity | Share covered, COP | IEA HPT Annex 58 |
| Refrigerant leaks | Refrigerant | Cut | IPCC AR6 potentials, as in the ledger |
| Other refrigerant | Refrigerant | New warming potential | IPCC AR6 potentials |
| Meters | Nothing by itself | Cost | IPMVP, public page |
| Energy management | What the others leave | Savings; meters must be there | Judgement, marked low confidence |
| Power from kiln heat | – | **Described only, cannot be calculated** | – |
| Electric process heat | – | **Described only** | – |
| Battery | – | **Described only** | – |

The last three need data the ledger does not have: kiln temperatures, loads by the hour. The plan answers `NOT_MODELLED` for them. Every measure also needs cost, change of yearly cost, lifetime, lead time and days of standstill.

## When a measure may be recommended

Every value must have a class and a source in words. One missing entry makes the measure "not eligible", with the name of the entry.

| Class | Meaning |
|---|---|
| `APPROVED_RECORD` | From the ledger |
| `MEASURED` | Measured on site |
| `SUPPLIER_QUOTE` | Offer |
| `ENGINEER` | Judgement of a named engineer |
| `PUBLISHED` | Published source |
| `ILLUSTRATIVE` | Invented. Any plan with such a value is marked as illustrative |

**The class is stated by the person who enters it.** CarbonOS checks that it is there. It cannot check that an offer exists.

Values are also refused when physics forbids them:

| Refused | Why |
|---|---|
| A motor that is no better than the old one | No improvement |
| A drive that saves more than 1 − (speed ratio)³ | Cube law for fans and pumps without static lift |
| A boiler with losses as high as before | No improvement |
| A refrigerant with a higher warming potential | No improvement |
| Money in another currency without a rate, its date and its source | No silent conversion |

## Sources

| Id | Document | Read |
|---|---|---|
| `doe-steam-1`, `-2`, `-3`, `-4`, `-8` | US Department of Energy, steam tip sheets, 2012 | Yes |
| `doe-motor-11` | US Department of Energy, motor tip sheet 11, 2012 | Yes |
| `doe-air` | US Department of Energy, compressed air sourcebook, version 3, 2016 | The parts used |
| `lbnl-3970e` | Hasanbeigi, efficiency options for the textile industry, 2010 | The parts used |
| `iea-annex58` | IEA heat pump programme, Annex 58 task 1, 2023 | The parts used |
| `ghgp-scope2` | GHG Protocol Scope 2 Guidance, 2015 | The parts used; linked, not copied |
| `ipcc-ar6-gwp` | IPCC AR6 | The values the ledger already uses |
| `ipmvp` | IPMVP, Efficiency Valuation Organization | **Only the public page**, the full text needs an account |
| `taylor-2012`, `kesicki-2012` | Two papers on cost curves | **Only the abstracts** |

Addresses, checksums of the files read and licences: [source-manifest.json](evidence/source-manifest.json) and the library itself. No PDF is in the repository.

**What the sources do not do.** They describe plants in other countries, mostly in the USA and Japan, some of them old. They show that an effect exists and how it works. They give no value for a factory in Bangladesh, and the Studio offers none.

## Still missing for a real plan

A site survey, offers from suppliers, tariffs, an approved grid factor (condition B-05 of P02) and an engineer from outside who checks the library and the plan.
