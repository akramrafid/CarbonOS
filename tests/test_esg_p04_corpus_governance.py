"""P04: which documents may be cited as official is decided by the registry, not by a file lying in a folder."""
import copy
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "inference"))
from esg_rag import corpus_governance as cg, corpus_ingestion as ci  # noqa: E402


class Registry(unittest.TestCase):
    def setUp(self):
        self.docs = cg.load()

    def test_the_registry_keeps_its_own_rules_and_agrees_with_the_files(self):
        self.assertEqual(cg.problems(self.docs), [])
        manifest = {d["filename"]: d for d in json.loads(ci.OFFICIAL_MANIFEST_PATH.read_text(encoding="utf-8"))["documents"]}
        for name, entry in manifest.items():
            self.assertIsNotNone(cg.entry_for(name, self.docs), name)
            if entry["sha256"]:
                self.assertEqual(entry["sha256"], cg.entry_for(name, self.docs)["sha256"], name)
        for path in [*cg.OFFICIAL_DIR.glob("*.pdf"), *cg.REGISTRY_PATH.parent.glob("*.md")]:
            self.assertIsNotNone(cg.entry_for(path.name, self.docs), f"{path.name} is in the corpus without an entry")

    def test_only_current_indexed_documents_of_an_authority_can_be_cited(self):
        self.assertEqual({d["id"] for d in self.docs if d["citation_eligible"]}, {"ipcc-2006-v2-ch1", "ipcc-2006-v2-ch2"})
        self.assertEqual(next(d for d in self.docs if d["id"] == "bd-ndc-2021")["superseded_by"], "bd-ndc-3")
        for doc_id, change in (("bd-ndc-2021", {"citation_eligible": True}), ("demo-bd-grid-methodology", {"citation_eligible": True}),
                               ("bd-ndc-3", {"namespace": "official"}), ("ipcc-2006-v2-ch1", {"sha256": None}),
                               ("ipcc-2006-v2-ch1", {"tier": "tenant_private"}), ("bd-ndc-3", {"supersedes": None}),
                               ("ghgp-scope2-2015", {"filename": "V2_1_Ch1_Introduction.pdf"})):
            docs = copy.deepcopy(self.docs)
            next(d for d in docs if d["id"] == doc_id).update(change)
            self.assertTrue(cg.problems(docs), (doc_id, change))

    def test_a_file_that_matches_its_hash_is_not_indexed_without_the_registry(self):
        docs = copy.deepcopy(self.docs)
        one = next(d for d in docs if d["id"] == "ipcc-2006-v2-ch2")
        one.update(citation_eligible=False, namespace="none", status="METADATA_ONLY")
        with mock.patch.object(cg, "load", return_value=docs):
            registry, _ = ci.build_default_registry(include_official=True, include_demo=False)
        self.assertEqual([s for s in registry.documents if "ch2" in s], [])
        self.assertEqual(len(registry.documents), 1)
        self.assertFalse(cg.may_cite("unknown.pdf", "0" * 64, self.docs))
        self.assertEqual({d["status"] for d in cg.public_list(is_demo=False)} & {"DEMO_ONLY"}, set())
        self.assertFalse(cg.may_cite("V2_1_Ch1_Introduction.pdf", "0" * 64, self.docs))


if __name__ == "__main__":
    unittest.main()
