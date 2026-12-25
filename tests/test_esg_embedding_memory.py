"""The search model takes 1.6 GB. Opening a page must not load it, and simultaneous questions share one copy."""
import os
import sys
import threading
import time
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from esg_harness import ESGApiTestCase, auth  # noqa: E402
from esg_rag import ingest  # noqa: E402


class TestEmbeddingMemory(ESGApiTestCase):
    def setUp(self):
        super().setUp()
        patches = [mock.patch.object(ingest, "_embedding_model", None), mock.patch.object(ingest, "_embedding_model_target", None),
                   mock.patch.dict(os.environ, {"ESG_FAST_EMBEDDING": "0"})]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def test_the_status_page_does_not_load_the_model(self):
        with mock.patch.object(ingest, "get_embedding_model", side_effect=AssertionError("loaded")) as load:
            res = self.client.get("/api/esg/copilot/status", headers=auth("user-a"))
        self.assertEqual(res.status_code, 200, res.text)
        load.assert_not_called()

    def test_simultaneous_questions_load_one_copy(self):
        loads = []

        class Model:
            def __init__(self, *_a, **_k):
                loads.append(1)
                time.sleep(0.05)

        with mock.patch.dict(sys.modules, {"sentence_transformers": types.SimpleNamespace(SentenceTransformer=Model)}):
            threads = [threading.Thread(target=ingest.get_embedding_model) for _ in range(6)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(len(loads), 1)

    def test_simultaneous_questions_build_one_index(self):
        from esg_rag import bilingual_retrieval, corpus_ingestion, router
        built = []

        def retriever(*_a, **_k):
            time.sleep(0.05)
            built.append(1)
            return object()

        with mock.patch.object(router, "_LAZY_COPILOT_RETRIEVER", None), mock.patch.object(router, "_LAZY_COPILOT_COVERAGE", None), \
                mock.patch.object(corpus_ingestion, "build_default_registry", return_value=(None, None)), \
                mock.patch.object(bilingual_retrieval, "BilingualCorpusRetriever", side_effect=retriever):
            threads = [threading.Thread(target=router._get_lazy_copilot_retriever) for _ in range(6)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(len(built), 1)


if __name__ == "__main__":
    unittest.main()
