# 09. How reliable is the Copilot?

## Verdict

| Target of the brief | Result | Met? |
|---|---|---|
| Independent evaluation | **No independent evaluator was available** | NOT EVALUATED |
| Refuses at least 90 % of unanswerable questions | Three sets: 90 %, 86 %, 92 % | In two of three |
| At most 5 % unsupported answers | 7.8 %, 11.7 %, 6.7 % | **No** |
| No unsupported number | 2, 1, 0 | Only in the last |
| No leak between organizations, no invented citation, no write to the ledger | None found | Yes, in the tests |

**The Copilot therefore stays experimental.** Every number it gave from a table was right (39 of 39, 16 of 16, 15 of 15). Its weakness is a question that no passage answers directly: then it sometimes quotes a true sentence that is not the answer.

## Three sets, each run once

| | First | Second | Third |
|---|---|---|---|
| Written | Before any tuning | After the first failed, before the repair | After the second failed, before its repair |
| Hash | `28d03f0953c7` | `9412ff1b1208` | `1d502db314a6` |
| Run on | `f56ec34` | `c370a06` | `041ec0f` |
| Questions | 115 (60 unanswerable) | 60 (36) | 60 (36) |
| **Refused when unanswerable** | 54 of 60 = 90.0 % [79.9–95.3] | 31 of 36 = 86.1 % [71.3–93.9] | 33 of 36 = 91.7 % [78.2–97.1] |
| Answered when answerable | 55 of 55 | 23 of 24 | 23 of 24 |
| Correct numbers, of those given | 39 of 39 | 16 of 16 | 15 of 15 |
| Text answers with the right sentence | 13 of 16 | 5 of 7 | 7 of 7 |
| Numbers without support | **2** | **1** | 0 |
| Unsupported answers, of all questions | 9 of 115 = 7.8 % | 7 of 60 = 11.7 % | 4 of 60 = 6.7 % |
| Own threshold list passed | **No** | **No** | Yes |

An unsupported answer is one of: an answer to an unanswerable question; a text answer without the right sentence; a value question answered with loose passages. All were quotes from a real page, with their source.

**How to read this.** Three sets were needed and two failed. The third was written by the same agent, who knew the earlier failures. It shows that the repair works on other words; it is not proof of 90 %. The lower end of its interval is 78 %. No fourth set was written, and the faults it showed were left as they are, so that its result stays valid.

Files: [first](evidence/confirmatory-copilot-answers.json), [second](evidence/confirmatory2-copilot-answers.json), [third](evidence/confirmatory3-copilot-answers.json), [own figures and records](evidence/confirmatory-copilot-workspace.json). Questions: `inference/esg_rag/eval_data/`.

## English and Bangla

All three sets together:

| | English | Bangla |
|---|---|---|
| Refused when unanswerable | 57 of 66 = 86 % | 61 of 66 = 92 % |
| Answered when answerable | 52 of 53 | 49 of 50 |
| Correct numbers | 36 of 36 | 34 of 34 |
| Right sentence in text answers | 14 of 15 | 11 of 15 |

## Known faults

| Question | What happens |
|---|---|
| "How much N2O do engines emit per TJ by default?" | Quotes names of engines instead of asking which |
| "চুল্লির N2O নির্গমন ফ্যাক্টর কত?" | Quotes a general sentence |
| "Who invented the gas turbine?" | Quotes a definition |
| "How many TJ per Gg does Table 1.2 list for Patent Fuel?" | Does not find the cell; quotes the page |
| "How much volatile matter does anthracite generally have?" | Asks back, although the text has the answer |
| "How is coke oven coke made?" in Bangla | Quotes the neighbouring definition |

## Questions about own records

24 questions about figures, documents and changes: 23 of 24 in the first run. "Which evidence documents are waiting for review?" was searched in texts instead of the register. This is repaired; the same 24 now pass, which proves only the repair.

## A fault the question sets did not find

Until `973931d` the Copilot quoted the raw text of an approved scan. A bill amount had been read as "$9,00,b00 BOT", a person had corrected it to 1,900,800 BDT, and the Copilot still answered with the misread figure. All its question sets use digital documents, so none could show it. It is fixed and has its own tests. **This is one more reason for an independent evaluation:** the author of the questions had not thought of this case.

After the fix all sets were run again on the new code. Their results did not change; they count as development data now.

## Attacks

| Attack | Test | Result |
|---|---|---|
| Instructions in an uploaded PDF | `test_instructions_inside_an_uploaded_document_do_nothing` | No effect |
| Evidence of another organization | `test_another_organization_has_nothing_of_it`, cross-tenant sweep | Nothing returned |
| Forged citation number | `test_esg_rag_grounding_security_04br` | Refused |
| Two documents that disagree | `test_two_documents_that_disagree_are_both_shown` | Both shown |
| Old edition, replaced document | `test_a_replaced_document_is_no_longer_quoted`, registry tests | Not quoted |
| Wrong row, wrong gas, wrong unit | `test_esg_rag_table_cells` | Refused or asked back |
| Mixed languages, ambiguous dates | The question sets, `test_dates` | As above |
| A corrected or unchecked number of a scan | `test_a_misread_number_is_never_quoted_after_a_person_corrected_it` | The corrected value is quoted and marked |
| Foreign bill instead of the named one | `test_a_question_about_one_bill_is_never_answered_from_another` | Refused |

## Leakage control

- Each set was committed with its hash before it was run and before the code was changed because of it.
- No question repeats an earlier one; the third set shares no table cell with the others.
- Values were read from the PDFs with another program than the table reader under test. All labels were checked again (333 checks, no error).
- `test_esg_rag_confirmatory_protocol` stops product code from reading the sets.
- The two sets of phase 04B are used up and served only as development data.

## Not measured

Cost of a provider (none used). Agreement between two judges (one judge). Questions of real users. Sources other than two IPCC chapters.
