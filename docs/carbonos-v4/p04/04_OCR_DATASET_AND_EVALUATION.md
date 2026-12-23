# 04. OCR data and evaluation

## Verdict

| Question | Answer |
|---|---|
| Accuracy on real bills | **NOT EVALUATED.** There are 0 real bills; at least 200 from five issuers are needed |
| Real-world acceptance (≥ 97 % correct, < 0.5 % wrong without review) | **BLOCKED** until such bills exist |
| Behaviour on drawn pages | Measured, see below. **It says nothing about accuracy on real bills** |

No real document was imitated or invented to fill the gap.

## Synthetic measurement

`python -m esg_rag.doc_eval_pixels` draws pages of five fictional issuers in three forms (English, Bangla, Bangla with Latin digits), damages them in seven ways, and reads them exactly as an upload is read. The set for the final result uses other seeds and values than the set used for improvement. It was frozen first and run **once**, on `f56ec34`.

| | |
|---|---|
| Pages | 105 = 5 issuers × 3 languages × 7 qualities |
| Manifest | `d001fce5974f3e32776a6a7909cfe70fc58d25a00086876be7bd1d58d58595f6` |
| Reader | Tesseract 5.5.3, ben + eng |
| Result file | [confirmatory-ocr-synthetic.json](evidence/confirmatory-ocr-synthetic.json) |

"Accepted" means: proposed without any flag. In the product a person still confirms every value, so it measures what a careless check could let through. Intervals are 95 % Wilson intervals.

| Measure | Count | Share | Interval |
|---|---|---|---|
| Consumption and unit correct, of those accepted | 48 of 48 | 100 % | 92.6–100 % |
| Consumption accepted, of those legible | 48 of 82 | 58.5 % | 47.7–68.6 % |
| Wrong but accepted, all fields | 0 of 605 | 0 % | 0–0.63 % |
| Wrong but accepted, critical fields | 0 of 389 | 0 % | 0–0.98 % |
| Invented where nothing is legible | 0 of 23 | 0 % | 0–14.3 % |
| Fields proposed correctly (precision) | 696 of 723 | 96.3 % | 94.6–97.4 % |
| Fields found (recall) | 696 of 922 | 75.5 % | 72.6–78.2 % |
| Fields sent to a person | 317 of 922 | 34.4 % | 31.4–37.5 % |
| Fields a person has to correct or add | 226 of 922 | 24.5 % | 21.8–27.4 % |
| Layout recognised / wrong layout | 95 / 0 of 105 | 90.5 % / 0 % | |
| Documents that could not be read | 0 of 105 | 0 % | 0–3.5 % |
| Character error rate | | 4.9 % | |
| Time for a page | | median 1.9 s, p95 3.05 s | |

Even here the upper ends of the intervals (0.63 %, and 92.6 % at the lower end) do not prove the targets. The set is too small for that.

**By language**

| | Consumption accepted | Wrong accepted | Found | Character errors |
|---|---|---|---|---|
| English | 26 of 27 | 0 of 265 | 93 % | 0.8 % |
| Bangla, Latin digits | 22 of 27 | 0 of 201 | 75 % | 4.7 % |
| Bangla, Bangla digits | **0 of 28** | 0 of 139 | 58 % | 9.3 % |

Tesseract reports almost no confidence for long Bangla numbers. The consumption on such a bill therefore always went to a person. That is safe, and it saves the least work where Bangladesh needs it most.

**By quality:** worst are fax at 150 dpi (found 54 %) and 100 dpi (63 %); clean scans at 300 dpi reach 86 %. **By issuer:** worst is the fictional "coast gas" (60 %), with its layout recognised on 14 of 21 pages.

## What improvement did

On the 105 pages of the development set, before and after P04's changes ([file](evidence/development-ocr-synthetic.json)):

| | Before | After |
|---|---|---|
| Consumption correct when accepted | 24 of 26 | 49 of 50 |
| Wrong but accepted | 27 of 343 | 1 of 619 |
| Fields found | 36 % | 75 % |
| Character errors | 38.2 % | 4.9 % |

One wrong value remains there: 23673 was read as 29699 by **both** readings. Two agreeing readings are therefore no proof.

One setting of the measuring program was changed on the development set: the word by which it recognises its own fictional issuers. This is not part of the product.

## Does a server read the same?

No, slightly less. The final result above was measured on a Mac with Tesseract 5.5.3. CI now builds the real service image and reads the development pages in it, on every push ([file](evidence/development-ocr-server-image.json)):

| 105 development pages | Image before (Debian 12, Tesseract 5.3.0) | **Image now (Debian 13, 5.5.0)** | Mac (5.5.3) |
|---|---|---|---|
| Fields found | 62 % | **73 %** | 75 % |
| Of these at 150 dpi fax quality | 18 % | **56 %** | 58 % |
| Consumption accepted | 40 of 85 | **47 of 85** | 50 of 85 |
| Wrong but accepted | 1 of 508 | **1 of 596** | 1 of 619 |
| Invented | 0 of 20 | **0 of 20** | 0 of 20 |

The one wrong value is the same 23673 on all three. CI fails if more than 1 % of the critical values are wrong without a flag. The final set was not run on the server image, because it is meant to be run once.

After the final run one rule was added: a number in two scripts is refused (`3d2efba`). On the development pages it removed four wrong proposals and no correct one.

A second change (`e28c8c9`) stops the reader from erasing the stems of large letters in a close photograph. The picture given to Tesseract was compared before and after for all 210 pages of the development and final sets: not one pixel differs, so the results above still hold. The test pages are all whole pages; **a photograph of only a part of a bill is not among them.**

## Leakage control

- Pages used for improvement and for the result share no seed, value or file.
- `test_esg_rag_confirmatory_protocol` fails if product code mentions the evaluation data.
- The writer of the pages and of the reader is the same agent. **There was no independent annotator.**

## What is needed for real acceptance

**Documents.** At least 200 bills, five or more issuers, at least 20 for each issuer. For each: electricity and gas, digital and scanned, some phone photographs, Bangla digits, several meters, at least 30 with estimated or corrected readings.

**Consent.** The customer signs, for each document or batch:

1. what is used: the bill and its values;
2. for what: testing the reader, not training a model, unless agreed separately;
3. where: encrypted, on a named computer, not in the public repository;
4. who sees it: named people;
5. until when, and how to withdraw;
6. whether name, address and account number are to be blackened first.

**Ground truth.** Two people type the values without seeing the machine's result or each other's. A third decides where they differ. For every file: issuer, language, quality, consent reference, SHA-256, both labels, final label.

**Split.** By document and by customer: 40 % for improvement, 60 % closed. The closed part is run once.

**Run.** `python -m esg_rag.doc_eval_pixels --real <folder> --out report.json`. The program reports NOT_EVALUATED until it finds 200 documents, five issuers, consent and two labellers.

To show "below 0.5 % wrong" with 95 % certainty, about 600 accepted fields without a single error are needed, or about 950 with one.
