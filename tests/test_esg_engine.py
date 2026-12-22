"""
Extraction benchmark and invalid-document tests
"""

import unittest
import sys
import os

# Add inference directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../inference'))
from esg_rag.atlas_benchmark import run_atlas_eval_suite

class TestESGCalculationEngine(unittest.TestCase):
    def test_atlas_benchmark_suite(self):
        eval_res = run_atlas_eval_suite()
        self.assertEqual(eval_res["total_test_cases"], 10)
        self.assertGreaterEqual(eval_res["metrics"]["parameter_accuracy_pct"], 90.0)
        self.assertGreaterEqual(eval_res["metrics"]["scope_classification_pct"], 90.0)

    def test_scenario_f_invalid_document_no_fabricated_metrics(self):
        """
        Master Prompt Phase 9.1 & Regression Scenario F:
        A user uploads an invalid or malformed source document.
        Expected: Safe validation response, no invented consumption values, zero emissions,
        and no fabricated utility segments.
        """
        from esg_rag.extractor import regex_heuristic_extraction, detect_all_utility_segments
        
        # 1. Test malformed / non-utility text with regex_heuristic_extraction
        malformed_doc = "Board Meeting Minutes: Executive committee approved Q3 office catering supplier."
        res_heuristic = regex_heuristic_extraction(malformed_doc)
        
        self.assertEqual(res_heuristic.get("status"), "NO_METRICS_DETECTED")
        self.assertIsNone(res_heuristic.get("overall_confidence"))  # rule match: no model confidence
        self.assertEqual(sum(res_heuristic["parameters"].values()), 0.0)
        self.assertEqual(len(res_heuristic["details"]), 0)
        
        # Must NOT invent default 14,200 L diesel or 156,000 kWh electricity
        self.assertEqual(res_heuristic["parameters"]["diesel"], 0.0)
        self.assertEqual(res_heuristic["parameters"]["electricity"], 0.0)
        
        # 2. Test malformed text with detect_all_utility_segments
        res_segments = detect_all_utility_segments(malformed_doc)
        self.assertEqual(res_segments.get("status"), "NO_SEGMENTS_DETECTED")
        self.assertEqual(res_segments.get("total_segments_detected"), 0)
        self.assertEqual(res_segments.get("total_emissions_tco2e"), 0.0)
        self.assertEqual(len(res_segments.get("segments", [])), 0)
        self.assertNotIn("audit_seal", res_segments)  # software never seals or verifies extracted data
        self.assertEqual(res_segments.get("review_status"), "REVIEW_REQUIRED")

if __name__ == '__main__':
    unittest.main()

