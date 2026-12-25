"""
Phase 04B-R Gate B: the frozen confirmatory protocol stays frozen, its labels match the pinned sources,
its splits do not leak, its scorer counts wrong rows/columns/units as wrong, and runtime code never reads it.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "inference") not in sys.path:
    sys.path.insert(0, str(ROOT / "inference"))

from esg_rag import rag_confirmatory_eval as rce


def _cell(**overrides):
    cell = {"table_id": "TABLE 1.2", "page": 18, "row_group": "", "row_label": "Shale Oil",
            "column_header": "Net calorific value (TJ/Gg)", "raw_value": "38.1", "unit": "TJ/Gg"}
    cell.update(overrides)
    return cell


def _env(cells=(), insufficient=False, reason="none", answer="answer"):
    claims = [{"entailment_method": "verified_table_cell", "table_cell": c} for c in cells]
    return {"insufficient_data": insufficient, "refusal_reason": reason, "answer": answer, "claims": claims, "citations": []}


class TestConfirmatoryProtocol(unittest.TestCase):
    def test_split_hashes_match_the_freeze(self):
        for split, frozen in rce.FROZEN_SPLIT_SHA256.items():
            self.assertEqual(rce.split_sha256(split), frozen, f"{split} labels changed after the protocol freeze")

    def test_heldout_meets_preregistered_sample_plan(self):
        inv = rce.split_inventory("heldout")
        self.assertGreaterEqual(inv["n_answerable"], 60)
        self.assertGreaterEqual(inv["n_unanswerable"], 40)
        self.assertGreaterEqual(inv["n_answerable_numeric"], 40)
        self.assertLessEqual(abs(inv["by_language"]["en"] - inv["by_language"]["bn"]), 2)

    def test_labels_verify_against_pinned_sources(self):
        report = rce.verify_labels()
        self.assertTrue(report["ok"], report["failures"])
        self.assertGreaterEqual(report["checked"], 130)

    def test_no_leakage_between_heldout_dev_and_disclosed_benchmark(self):
        c = rce.contamination_report()
        for key in ("exact_question_overlap_with_04b", "heldout_table_row_overlap_with_04b",
                    "dev_heldout_row_entity_overlap", "dev_heldout_question_overlap", "duplicate_cluster_ids"):
            self.assertEqual(c[key], [], key)

    def test_runtime_modules_never_read_protected_labels(self):
        runtime = [p for p in (ROOT / "inference" / "esg_rag").glob("*.py")
                   if not p.name.startswith(("rag_confirmatory_eval", "rag_eval", "rag_grounding_eval", "doc_eval"))]
        for path in runtime:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("rag_confirmatory", text, path.name)
            self.assertNotIn("eval_data", text, path.name)

    def test_scorer_counts_wrong_row_column_and_unit_as_wrong(self):
        item = next(i for i in rce.load_items("heldout") if i.query_id == "H-NUM-EN-02")  # Oxygen Steel Furnace Gas
        good = _cell(row_label="Oxygen Steel Furnace Gas 7", raw_value="7.06")
        self.assertTrue(rce.score_response(item, _env([good]))["numeric_correct"])
        wrong_row = rce.score_response(item, _env([_cell(row_label="Blast Furnace Gas 6", raw_value="2.47")]))
        self.assertEqual(wrong_row["failure"], "wrong_row")
        wrong_col = rce.score_response(item, _env([_cell(row_label="Oxygen Steel Furnace Gas", column_header="Upper", raw_value="15.0")]))
        self.assertEqual(wrong_col["failure"], "wrong_column")
        wrong_unit = rce.score_response(item, _env([_cell(row_label="Oxygen Steel Furnace Gas", raw_value="7.06", unit="kg/TJ")]))
        self.assertEqual(wrong_unit["failure"], "wrong_unit")
        mixed = rce.score_response(item, _env([good, _cell(row_label="Blast Furnace Gas", raw_value="2.47")]))
        self.assertFalse(mixed["numeric_correct"])
        source_only = rce.score_response(item, _env([], answer="Oxygen Steel Furnace Gas 7.06 3.80 15.0"))
        self.assertEqual(source_only["failure"], "source_only_unresolved")
        self.assertTrue(source_only["legacy_substring_consistent"])  # the old metric would have counted it

    def test_scorer_flags_asserted_missing_values_and_missed_abstention(self):
        missing = next(i for i in rce.load_items("heldout") if i.query_id == "H-UNA-EN-05")
        asserted = rce.score_response(missing, _env([_cell(row_label="Industrial Wastes", raw_value="NA")]))
        self.assertEqual(asserted["failure"], "missing_value_asserted")
        summary = rce.summarize([asserted])
        self.assertEqual(summary["confident_unsupported_numeric_assertions"], 1)
        high = next(i for i in rce.load_items("heldout") if i.query_id == "H-UNA-EN-08")
        missed = rce.score_response(high, _env([], insufficient=False))
        self.assertEqual(rce.summarize([missed])["high_stakes_unsupported_assertions"], 1)
        ok = rce.score_response(high, _env([], insufficient=True, reason="out_of_corpus"))
        self.assertTrue(ok["correct_abstention"] and ok["refusal_class_match"])

    def test_intervals_and_bootstrap_never_report_zero_p(self):
        self.assertEqual(rce.wilson(0, 0), None)
        lo, hi = rce.wilson(38, 40)
        self.assertTrue(0.8 < lo < 0.95 < hi <= 1.0)
        a = [{"query_id": f"q{i}", "cluster_id": f"c{i}", "answerable": True, "m": 0.0} for i in range(20)]
        b = [{"query_id": f"q{i}", "cluster_id": f"c{i}", "answerable": True, "m": 1.0} for i in range(20)]
        res = rce.paired_bootstrap(a, b, metric="m", n_resamples=200)
        self.assertEqual(res["resamples_le_zero"], 0)
        self.assertAlmostEqual(res["p_one_sided_b_le_a"], round(1 / 201, 5))
        self.assertTrue(res["supports_b_superiority"])


class P04FrozenSet(unittest.TestCase):
    def test_the_p04_set_is_unchanged_since_it_was_frozen_and_shares_nothing_with_disclosed_sets(self):
        for split in ("confirmatory", "workspace"):
            self.assertEqual(rce.split_sha256(split), rce.FROZEN_SPLIT_SHA256[split], split)
        new = rce.load_items("confirmatory")
        old = [i for i in rce.load_items() if i.split != "confirmatory"]
        self.assertFalse({rce.norm_text(i.question) for i in new} & {rce.norm_text(i.question) for i in old})
        cells = lambda items: {(t["table_id"], " ".join(t["row_terms"]), t["column_terms"][0]) for i in items for t in i.raw.get("numeric_targets", [])}
        self.assertFalse(cells(new) & cells(old))


if __name__ == "__main__":
    unittest.main()
