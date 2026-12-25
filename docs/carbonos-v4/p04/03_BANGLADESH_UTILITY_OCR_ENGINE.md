# 03. Reading Bangladesh utility bills

## How a page is read

1. **Text layer first.** A digital PDF is read directly. If letters are missing in its fonts, the picture of the page is read instead.
2. **Picture.** 300 dpi, turned upright, straightened, light evened out, table lines removed.
3. **Tesseract** with Bangla and English, on this computer. No page leaves it.
4. **Second reading** of every number and identifier, with one script at a time and other preparation. If the two readings differ, or the word can be read in both scripts, the confidence is set to 0.5 or less and a person decides.
5. **Layout profile.** Profiles are data, not code. They name the labels of a layout and the rules between its fields. If no profile fits, all numbers are listed and none is assigned.
6. **Rules.** Units, dates, readings, sums, duplicates and overlaps are checked.
7. **A person** confirms or corrects every value.

Files: `bill_extract.py`, `ocr.py`, `ocr_preprocess.py`, `bill_text.py`, `bill_rules.py`, `bill_service.py` in `inference/esg_rag/`.

The Tesseract version matters: see the server image in [04](04_OCR_DATASET_AND_EVALUATION.md). The service image uses 5.5.

## Issuers

| Issuer | Profile | Checked on a real bill |
|---|---|---|
| BPDB, DESCO, DPDC, BREB / Palli Bidyut, NESCO, WZPDCL | Draft in `bill_profiles/seed/electricity.yaml` | **No** |
| Titas and five other gas companies | Draft in `bill_profiles/seed/gas_and_other.yaml` | **No** |
| Fuel challan, refrigerant record, generator log | Draft | **No** |

These profiles describe the fields to expect. They hold **no invented label positions**, because no real bill was available, and they stay DRAFT until two people have approved them on real samples. One issuer may have several profiles, since its layouts differ.

## Fields

Issuer, account, facility, period, issue date, meter number, present and previous reading, multiplier, consumption with unit, tariff class, maximum demand, amount, tax and adjustments, bill number. For gas also measured volume, correction factor and corrected volume. Bills with several meters keep one group per meter.

A field that is not found is listed as missing. No default is ever filled in.

## Rules that stop a value

| Case | Result |
|---|---|
| `1.234`: thousand or decimal? | Refused as ambiguous, unless the bill's own form proves one reading |
| `03/04/2026`: March or April? | Refused, unless another date on the bill proves day first |
| Bangla and Latin digits in one number | Refused |
| Indian grouping `12,34,567` and Bangla digits | Read; wrong grouping is refused |
| Reading difference × multiplier ≠ consumption | Finding |
| Present reading lower than the previous one | Finding |
| Unknown unit | Refused |
| Same file, same bill number, same meter and overlapping period | Found across documents |
| Part of a page could not be read | `PAGE_NOT_READ`, and approval waits |
| Confidence below the limit of the field | Marked "unsure"; a person must look |

Limits of confidence, in one table in `bill_extract.py`: consumption and total cost 0.85; account, meter and period 0.80; name 0.70; address 0.65; all others 0.75. They are quality flags. **They are not calibrated probabilities**: that needs real bills.

## Review

The reviewer sees the original page with the place of each value, the text as it was read, the normalised value, findings, unsure values, documents that disagree, and the history. The page is described in [11](11_PREMIUM_FRONTEND_INTEGRATION.md).

Approving a document does not write to the ledger. A person posts the bill as a draft activity, and that draft needs its own approval by another person, as in P01 and P02.
