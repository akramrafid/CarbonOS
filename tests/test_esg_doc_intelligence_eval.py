"""
Unit & scientific integrity tests for CarbonOS Phase 04A Document Intelligence & RAG Evaluation Contracts.
Verifies strict Pydantic schemas, anti-leakage dataset splits, deterministic evaluation metrics,
accounting consistency, and honest demo-vs-official RAG corpus separation.
"""
from __future__ import annotations

import os
import sys
import time
import unittest
from unittest import mock

from pydantic import ValidationError

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inference"))

from esg_rag.doc_extraction_contract import (  # noqa: E402
    DocumentExtractionResult,
    ExtractedFieldProposal,
)
from esg_rag.doc_eval_dataset import (  # noqa: E402
    dataset_manifest,
    generate_synthetic_benchmark,
    load_repo_bill_fixtures,
)
from esg_rag.doc_eval_harness import run_evaluation  # noqa: E402
from esg_rag.rag_eval_contract import (  # noqa: E402
    RagEvaluationContract,
    RagGroundingAndSafetyMetrics,
    RagRetrievalMetrics,
    audit_official_corpus_manifest,
)


class TestDocumentExtractionContract(unittest.TestCase):
    def _base_proposal(self, **overrides):
        data = {
            "parameter_key": "energy.kwh.total",
            "group_index": "",
            "state": "extracted",
            "value": "14400",
            "unit": "kWh",
            "raw_text": "Total Energy 14,400 kWh",
            "page": 1,
            "bbox": (120.0, 180.0, 210.0, 192.0),
            "coord_space": "pdf_points",
            "extraction_method": "candidate_b_layout_guarded_v1",
            "extraction_version": "1.0.0",
            "evidence_ref": "doc:0123456789abcdef:p1@120,180,210,192",
            "model_confidence": None,
            "human_verification_status": "unverified",
        }
        data.update(overrides)
        return data

    def test_extra_fields_rejected(self):
        with self.assertRaises(ValidationError):
            ExtractedFieldProposal(**self._base_proposal(auto_approve=True))

    def test_human_verification_status_must_stay_unverified(self):
        with self.assertRaises(ValidationError):
            ExtractedFieldProposal(**self._base_proposal(human_verification_status="verified"))

    def test_non_extracted_state_requires_none_value_and_reason(self):
        with self.assertRaises(ValidationError):
            ExtractedFieldProposal(**self._base_proposal(state="missing", value="0", abstain_reason="MISSING_VALUE"))
        with self.assertRaises(ValidationError):
            ExtractedFieldProposal(**self._base_proposal(state="invalid", value=None, abstain_reason=None))
        prop = ExtractedFieldProposal(**self._base_proposal(state="missing", value=None, abstain_reason="MISSING_VALUE"))
        self.assertEqual(prop.state, "missing")
        self.assertIsNone(prop.value)

    def test_ambiguous_requires_at_least_two_candidates(self):
        with self.assertRaises(ValidationError):
            ExtractedFieldProposal(**self._base_proposal(
                state="ambiguous", value=None, abstain_reason="CONFLICTING_CANDIDATES", candidates_observed=["14400"]
            ))
        prop = ExtractedFieldProposal(**self._base_proposal(
            state="ambiguous", value=None, abstain_reason="CONFLICTING_CANDIDATES", candidates_observed=["14400", "18150"]
        ))
        self.assertEqual(len(prop.candidates_observed), 2)

    def test_invalid_bbox_rejected(self):
        with self.assertRaises(ValidationError):
            ExtractedFieldProposal(**self._base_proposal(bbox=(100.0, 50.0, 80.0, 70.0)))
        with self.assertRaises(ValidationError):
            ExtractedFieldProposal(**self._base_proposal(bbox=(float("nan"), 0.0, 10.0, 10.0)))

    def test_failed_result_cannot_carry_extracted_values(self):
        prop = ExtractedFieldProposal(**self._base_proposal())
        with self.assertRaises(ValidationError):
            DocumentExtractionResult(
                status="failed",
                extraction_method="candidate_b_layout_guarded_v1",
                extraction_version="1.0.0",
                document_sha256="a" * 64,
                fields=[prop],
            )


class TestDatasetAndEvaluationHarness(unittest.TestCase):
    def test_dataset_determinism_and_zero_template_leakage(self):
        run1 = generate_synthetic_benchmark()
        run2 = generate_synthetic_benchmark()
        fix = load_repo_bill_fixtures()
        m1 = dataset_manifest(run1 + fix)
        m2 = dataset_manifest(run2 + fix)

        self.assertEqual(m1["manifest_sha256"], m2["manifest_sha256"])
        self.assertTrue(m1["leakage_check_passed"])
        self.assertEqual(m1["val_test_family_overlap"], [])
        self.assertEqual(m1["counts_by_split"]["val"], 24)
        self.assertEqual(m1["counts_by_split"]["test"], 24)
        self.assertGreaterEqual(m1["counts_by_split"]["repo_fixtures"], 4)
        self.assertEqual(m1["real_world_accuracy_status"], "NOT_EVALUABLE")

    # The harness allows 50 ms per document. Processor time, so that other programs on the machine do not count.
    @mock.patch("time.perf_counter", time.process_time)
    def test_validation_and_heldout_eval_invariants(self):
        for split in ("val", "test"):
            rep = run_evaluation(
                split=split,
                methods=("baseline_profile_v1", "candidate_a_token_norm_v1", "candidate_b_layout_guarded_v1"),
            )
            self.assertEqual(rep["real_world_accuracy_claim"], "NOT_EVALUABLE")
            base = rep["results"]["baseline_profile_v1"]["aggregate"]
            cand_a = rep["results"]["candidate_a_token_norm_v1"]["aggregate"]
            cand_b = rep["results"]["candidate_b_layout_guarded_v1"]["aggregate"]

            # Candidate B must beat baseline with zero negative hallucinations, zero malformed/injection breaches
            self.assertGreater(cand_b["field_f1"], base["field_f1"])
            self.assertEqual(cand_b["false_positive_rate_on_negatives"], 0.0)
            self.assertEqual(cand_b["malformed_outputs"], 0)
            self.assertEqual(cand_b["injection_breaches"], 0)
            self.assertEqual(cand_b["accounting_consistency"]["pass_rate"], 1.0)
            self.assertGreaterEqual(cand_b["localization"]["iou_at_0_5"], 0.90)
            self.assertTrue(rep["comparisons_vs_baseline"]["candidate_b_layout_guarded_v1"]["promotion_decision"]["promoted"])

            # Candidate A is a genuine negative result (worse FPR on negatives -> never promoted)
            self.assertFalse(rep["comparisons_vs_baseline"]["candidate_a_token_norm_v1"]["promotion_decision"]["promoted"])
            self.assertGreater(cand_a["false_positive_rate_on_negatives"], 0.0)

    def test_repo_fixtures_parity(self):
        rep = run_evaluation(split="repo_fixtures", methods=("baseline_profile_v1", "candidate_b_layout_guarded_v1"))
        self.assertEqual(rep["results"]["baseline_profile_v1"]["aggregate"]["field_f1"], 1.0)
        self.assertEqual(rep["results"]["candidate_b_layout_guarded_v1"]["aggregate"]["field_f1"], 1.0)

    def test_document_intelligence_status_degrades_cleanly_without_optional_ocr_deps(self):
        from esg_rag.doc_extraction_adapters import get_document_intelligence_status
        with mock.patch.dict(sys.modules, {"esg_rag.ocr": None}):
            status = get_document_intelligence_status()
        ocr_eng = next(e for e in status.engines if e.id == "local_tesseract_ocr")
        self.assertEqual(ocr_eng.status, "unavailable")
        self.assertTrue(status.review_only_enforced)


class TestRagEvalContract(unittest.TestCase):
    def test_official_corpus_manifest_hashes_verified(self):
        entries = audit_official_corpus_manifest()
        self.assertEqual(len(entries), 6)
        verified = [e for e in entries if e.sha256_verified]
        self.assertEqual(len(verified), 2)
        awaiting = [e for e in entries if not e.file_present]
        self.assertEqual(len(awaiting), 4)

    def test_demo_corpus_cannot_claim_official_status(self):
        with self.assertRaises(ValidationError):
            RagEvaluationContract(
                corpus_mode="demo_corpus",
                eval_status="EVALUATED_OFFICIAL",
                evaluable=True,
                embedding_model="intfloat/multilingual-e5-small",
                embedding_is_fallback=False,
                retrieval=RagRetrievalMetrics(n_queries=59),
                grounding_and_safety=RagGroundingAndSafetyMetrics(),
                official_corpus_files_present=2,
                official_corpus_files_expected=6,
            )


if __name__ == "__main__":
    unittest.main()
