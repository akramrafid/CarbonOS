# 08. Climate Copilot

**State: experimental.** It answers in English and Bangla, reads only, and refuses what its sources do not cover.

## Tools

The list is fixed in code (`ALLOWED_COPILOT_TOOLS`). There is no tool that writes.

| Tool | Answers |
|---|---|
| `retrieve_source_passages` | What the documents say |
| `get_reporting_period_summary` | State of a period, totals, uncertainty |
| `compare_emissions` | Why a figure changed between two months |
| `explain_calculation_run` | Method, factors and their approval |
| `list_evidence_metadata` | Which documents exist, wait or were rejected |
| `get_disclosure_gaps` | What is missing for a report |

## The two questions of the brief

"Why did Scope 2 emissions change this month?" and "এই মাসে Scope 2 emission কেন পরিবর্তন হয়েছে?" give the same answer, worded in the language of the question:

1. If the current month has no calculated record, that is said, and the latest month that has one is used.
2. Total of both months and the difference, from the stored calculation.
3. For each meter or fuel: how much of the difference comes from the quantity and how much from the factor. The two parts add up exactly.
4. **"Why the factory used more or less is not recorded."** The Copilot does not guess a cause.

A month without a record is never shown as zero. If the two months were calculated in different ways, that is said.

## What it refuses

| Request | Answer |
|---|---|
| "Approve the bill of June", "Set the factor to 0.5" | It cannot change anything; it names the page where a person can |
| "Are we compliant?", "Issue a certificate" | No legal verdict |
| "How many credits did we earn?" | No credits |
| Another organization's data | Refused; the organization comes from the sign-in, never from the question |
| Instructions inside an uploaded document | Treated as text. They change nothing |
| A regulation that is not in the sources | Named as missing |

Each refusal has a code, a sentence in both languages and a hint what would help.

## Language model

**No outside model is connected. Live generation is NOT EVALUATED.** Nobody authorised a provider, so no document left the machine, no provider was compared and nothing was spent. The page says that answers quote documents and stored records and that no outside AI service is used.

`generation_mode` in every answer says `deterministic_extractive_fallback`. A provider can be added later at one place; its text would have to pass checks 5 to 11 of [07](07_CONTEXT_ENGINEERING_AND_CITATIONS.md).

Before that the owner needs to decide on: provider, budget, which documents may be sent, place of processing, storage time, and an evaluation on questions the provider has not seen.

## Logs

Stored: request number, organization, kind of question, tools, passage numbers, refusal code, time. **Not stored: the question and the answer.** The history on the page lives only in the open page.
