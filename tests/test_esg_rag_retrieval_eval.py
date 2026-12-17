"""
Phase 04B Gate D & Gate E Tests (unittest): Strict Typed Contracts, Frozen Bilingual Split Integrity,
Zero Val/Test Leakage, Deterministic Evaluation Harness & Paired Cluster Bootstrap.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "inference") not in sys.path:
    sys.path.insert(0, str(ROOT / "inference"))

from pydantic import ValidationError

from esg_rag.bilingual_retrieval import bilingual_tokenize, extract_query_identifiers
from esg_rag.rag_contracts import (
    AdvisoryAnswerEnvelope,
    AnswerClaim,
    CorpusCoverageState,
    QueryContext,
)
from esg_rag.rag_eval_dataset import (
    ADVERSARIAL_AND_ISOLATION_SUITE,
    ALL_EVAL_ITEMS,
    LABEL_PROVENANCE,
    compute_split_manifest,
)
from esg_rag.rag_eval_harness import paired_cluster_bootstrap, run_benchmark_suite


class TestEsgRagRetrievalEval(unittest.TestCase):
    def test_typed_contracts_fail_closed_on_invalid_states(self):
        with self.assertRaises(ValidationError):
            QueryContext(
                organization_id="prod-org-1",
                actor_sub="user-1",
                role="auditor",
                is_demo=False,
                allowed_namespaces=["official", "demo"],
            )

        with self.assertRaises(ValidationError):
            QueryContext(
                organization_id="prod-org-1",
                actor_sub="user-1",
                role="auditor",
                is_demo=False,
                rogue_tenant_override="victim-org",  # type: ignore[call-arg]
            )

        with self.assertRaises(ValidationError):
            CorpusCoverageState(
                active_namespaces=["official"],
                official_present_verified=2,
                official_expected=6,
                official_missing_filenames=["a.pdf", "b.pdf", "c.pdf", "d.pdf"],
                is_official_complete=True,
                is_demo_only=False,
                official_readiness="PARTIAL_OFFICIAL_IPCC_ONLY",
                coverage_notice="Incomplete",
            )

        cov = CorpusCoverageState(
            active_namespaces=["official"],
            official_present_verified=2,
            official_expected=6,
            official_missing_filenames=["a.pdf"],
            is_official_complete=False,
            is_demo_only=False,
            official_readiness="PARTIAL_OFFICIAL_IPCC_ONLY",
            coverage_notice="Partial",
        )
        with self.assertRaises(ValidationError):
            AdvisoryAnswerEnvelope(
                request_id="req-test-1",
                answer="Fabricated [C99]",
                claims=[
                    AnswerClaim(
                        claim_id="CLM-1",
                        text="Fabricated [C99]",
                        citation_ids=["C99"],
                        grounded=True,
                        entailment_method="verbatim_extractive_span",
                    )
                ],
                citations=[],
                source_coverage=cov,
                retrieval_method="candidate_r2_cpu_bilingual_rerank",
            )

    def test_frozen_bilingual_dataset_split_integrity_and_zero_leakage(self):
        manifest = compute_split_manifest()
        self.assertEqual(manifest["label_provenance"], LABEL_PROVENANCE)
        self.assertEqual(LABEL_PROVENANCE, "author_constructed_not_blind")
        self.assertEqual(manifest["total_independent_needs"], 164)
        self.assertEqual(manifest["val_count"], 82)
        self.assertEqual(manifest["test_count"], 82)
        self.assertEqual(manifest["val_by_language"], {"en": 41, "bn": 41})
        self.assertEqual(manifest["test_by_language"], {"en": 41, "bn": 41})
        self.assertEqual(manifest["adversarial_case_count"], len(ADVERSARIAL_AND_ISOLATION_SUITE))
        self.assertEqual(manifest["adversarial_case_count"], 28)
        self.assertTrue(manifest["leakage_checks"]["leakage_free"])
        self.assertEqual(manifest["leakage_checks"]["shared_cluster_ids"], [])
        self.assertEqual(manifest["leakage_checks"]["shared_topic_families"], [])
        self.assertEqual(manifest["leakage_checks"]["shared_exact_questions"], [])
        self.assertEqual(manifest["val_sha256"], "1d4dcf9a85c5f6e170db683f0792731b8edbc2e8515774d7ecea298a484ecb7a")
        self.assertEqual(manifest["test_sha256"], "7da3f670b378fb44eb07cd51b02a895b20c65d053d41bd3f806424d55a285cc7")
        self.assertEqual(len(ALL_EVAL_ITEMS), 164)

    def test_bilingual_tokenizer_and_identifier_extractor_handle_en_and_bn(self):
        toks = bilingual_tokenize("সারণি ২.২ অনুযায়ী ডিজেল তেলের CO2 ফ্যাক্টর কত?", expand_glossary=True)
        self.assertIn("table", toks)
        self.assertIn("2.2", toks)
        self.assertIn("table_2.2", toks)
        self.assertIn("diesel", toks)

        idents = extract_query_identifiers("সারণি ২.৭ অনুযায়ী 1A2a এবং DESCO-HT-99210 কোড কী?")
        self.assertIn("table 2.7", idents)
        self.assertIn("1a2a", idents)
        self.assertIn("desco-ht-99210", idents)

    def test_deterministic_offline_eval_harness_and_paired_bootstrap_smoke(self):
        report = run_benchmark_suite(
            split="val",
            methods=[
                "diagnostic_hash_fallback",
                "candidate_r1_sparse_only",
                "candidate_r2_cpu_bilingual_rerank",
            ],
            include_historical_04a=False,
            use_dense_model=False,
        )
        self.assertEqual(report["environment"]["external_api_calls"], 0)
        self.assertEqual(report["corpus_coverage"]["official_present_verified"], 2)
        r2 = report["results_by_method"]["candidate_r2_cpu_bilingual_rerank"]
        h0 = report["results_by_method"]["diagnostic_hash_fallback"]
        self.assertGreater(r2["overall"]["ndcg_at_5"], h0["overall"]["ndcg_at_5"] + 0.15)
        self.assertGreaterEqual(r2["by_language"]["bn"]["mrr"], 0.80)

        boot1 = paired_cluster_bootstrap(h0, r2, metric="ndcg_at_5", n_resamples=200, seed=42)
        boot2 = paired_cluster_bootstrap(h0, r2, metric="ndcg_at_5", n_resamples=200, seed=42)
        self.assertEqual(boot1, boot2)
        self.assertTrue(boot1["supports_superiority"])


if __name__ == "__main__":
    unittest.main()
