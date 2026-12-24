# 06. EU CBAM: data an exporter can prepare

## Textiles are not CBAM goods

Annex I of Regulation (EU) 2023/956 covers cement, electricity, fertilisers, iron and steel, aluminium and hydrogen. **T-shirts, yarn and fabric are not in it.** For a garment factory the page says "does not apply" and stops. The user enters the CN code; the software does not guess it from a name.

## Who declares?

The authorised CBAM declarant **in the EU**, by 30 September, for the first time in 2027 for goods of 2026. The exporter supplies data. CarbonOS writes a file called `CARBONOS_CBAM_SUPPORTING_DATA`. **It is no declaration, is sent nowhere and has no verifier.** The older export of declarations stays withdrawn (410).

The limit of 50 tonnes counts for **each importer** and calendar year, over all its goods. An exporter cannot use it on their own, so the page does not calculate it.

## What is calculated

Method of Implementing Regulation (EU) 2025/2547, for one installation and one calendar year:

| Step | Rule |
|---|---|
| Is the good covered? | CN code against Annex I and its exceptions |
| Does electricity count? | Only for cement, fertilisers and iron ore. For steel, aluminium and hydrogen it is shown for information |
| Emissions of the process | Direct emissions with heat, waste gases and exported power; never below zero |
| Purchased input goods | Actual values with a source, or the default value of Regulation 2026/1740 with its mark-up |
| Sharing among products | By tonnes; for cement by clinker content, for fertilisers by nitrogen |
| Do the processes add up? | To the total of the installation, within 5 % (**our own limit**, not the Regulation's) |

Mark-ups on default values: 10 % for 2026, 20 % for 2027, 30 % from 2028; fertilisers 1 %.

## When is the answer NOT CALCULABLE?

| Reason | |
|---|---|
| CN code invalid, missing or not in Annex I | A code twice |
| Quantity, direct emissions, electricity or a source is missing | A process without goods |
| Factor for electricity missing where it counts | Supply contract without proof |
| Clinker or nitrogen content missing | Kinds of goods mixed in one process |
| No default value for the code or country | Processes do not add up to the installation |
| Year before 2026, or a period that is not the calendar year without a reason | Electricity as a good; ammonia with by-products |

There is no partial total. Every missing item is named with its place.

**Energy bills are never turned into production quantities, and the Scope 1 and 2 total of the company is never offered as the emissions of a product.**

## Example (fictional)

A rolling mill, 20,000 t of steel products from 20,600 t of purchased billets, 1,500 t CO₂e of its own:

| | |
|---|---|
| Default for billets with 10 % mark-up | 4.3956 t CO₂e per tonne |
| Emissions of the products | 4.60247 t CO₂e per tonne |
| Share that rests on default values | **98.4 %** |

The lesson: with bought steel the supplier's actual value matters, not the mill. [JSON](evidence/exports/cbam.json), [CSV](evidence/exports/cbam.csv).

## Limits

- Free allocation, certificates and the price of carbon are not calculated.
- Default values are included for Bangladesh, for "other countries" and for an unknown origin. For another named country the answer is a refusal.
- Default values are not split into direct and indirect; they are counted as direct.
- Some default values exist only for ten-digit codes. With eight digits the answer is "no default value".
- The proposal COM(2025) 989 to extend the list of goods is not law and not included.
- The file has the content of the operator's report in part. **The official electronic format was not tested.**
- No CBAM specialist has checked the method.
