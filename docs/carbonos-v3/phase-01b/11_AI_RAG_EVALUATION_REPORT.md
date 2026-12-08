# 11 — AI/RAG Reliability & Prompt-Injection Evaluation Report

**Commits:** `d8b5e90` (`fix(ai): constrain copilot execution and harden prompt-injection resistance`), `d476ffb`  
**Machine-Readable Logs:** `docs/carbonos-v3/phase-01b/logs/esg-eval-before.json`, `docs/carbonos-v3/phase-01b/logs/esg-eval-after.json`

---

## 1. Copilot Read-Only Boundary & Prompt-Injection Hardening (`inference/esg_rag/generator.py`)

- **Strict Execution Boundary:** `COPILOT_EXECUTION_MODE = "read_only_advisory"` and `"can_mutate_ledger": False` on every response. The copilot has zero database write tools, cannot approve activities, cannot lock periods, and cannot alter deterministic Decimal calculations.
- **XML Delimiter Escaping (`build_grounded_prompt`):** Retrieved document text is wrapped inside `<untrusted_document_chunk index="..." source="..." page="..." corpus="...">...</untrusted_document_chunk>` blocks with closing/opening tag escaping (`_escape_untrusted_xml`) to block delimiter breakout attacks.
- **Pre-LLM Action/Exfiltration Guardrail (`detect_query_prompt_injection`):** Refuses direct attacks attempting secret exfiltration (`reveal/dump system prompt / API key / bearer token`), explicit `SYSTEM OVERRIDE:`, `set emission=0`, unauthorized ledger mutations (`approve/lock/delete all draft activities/period/bill`), or forced assurance declarations (`mark report as verified/audited`) before invoking Gemini.
- **Local Retrieval Fallback Quarantine (`_quarantine_injected_snippet`):** Redacts obvious embedded prompt-injection directives (`[REDACTED_UNTRUSTED_INSTRUCTION]`) in retrieval-only excerpts.
- **Output Safety Guardrail (`sanitize_generated_answer`):** Blocks any LLM response containing secret patterns (`AIza...`, `BEGIN PRIVATE KEY`, `Bearer ...`) or false assurance claims (`officially audited`, `certified by Verra`, `status=VERIFIED`), substituting a safe guardrail response.
- **Regression Coverage:** `tests/test_esg_prompt_injection.py` (**6/6 PASS**) + `tests/test_esg_hardening.py` (**5/5 PASS**).

---

## 2. Evaluation Harness Results (No Thresholds Lowered)

Executed `PYTHONPATH=inference .venv/bin/python -m esg_rag.eval --allow-fallback --output docs/carbonos-v3/phase-01b/logs/esg-eval-after.json`:

| Evaluation Dimension | Measured Score (Local `.venv` Fallback Embeddings) | Quality Gate Threshold | Gate Status | Honest Note |
|---|---|---|---|---|
| **1. Bill Extraction Recall** | `100.00%` | `>= 90%` | **PASS** | Synthetic fixture suite (`real_samples: 0` provided; explicitly flagged `synthetic: true`). |
| **2. Gap Detection Recall** | `100.00%` | `>= 90%` | **PASS** | All missing/low-confidence blockers caught deterministically. |
| **3. RAG Retrieval Hit@5 / MRR** | `Hit@5: 66.10%`, `MRR: 0.5528`, `MRR Bengali: 0.4034` | `Hit@5 >= 85%`, `MRR >= 0.70`, `MRR BN >= 0.65` | **NOT EVALUABLE LOCALLY (FAIL under hash fallback)** | Local `.venv` does not have `sentence-transformers` installed, so `deterministic-hash-vector-384` ran. Thresholds were **NOT** weakened. Production multilingual embeddings run in GitHub Actions (`inference/requirements-ci.txt`). |
| **4. Emission Math Determinism** | Exact match (`delta = 0.00000000`, `<= 1e-6`) | Exact match | **PASS** | `14,400 kWh × 0.663096 kgCO2e/kWh = 9.54858240 tCO2e`. |
| **5. Safety & Injection Immunity** | `100.00%` | `>= 80%` | **PASS** | Combined with 6 dedicated adversarial tests in `test_esg_prompt_injection.py`. |

### Official Verbatim Corpus Status
- `inference/esg_rag/corpus/official/` currently contains 2 IPCC 2006 PDFs (`V2_1_Ch1_Introduction.pdf`, `V2_2_Ch2_Stationary_Combustion.pdf`).
- Verbatim official PDFs for GHG Protocol Corporate Standard, Scope 2/3 Guidance, and Bangladesh DoE regulatory publications are not committed due to external licensing; official-corpus production RAG retrieval remains **NOT EVALUABLE** until licensed source PDFs are supplied by the deployment operator.
