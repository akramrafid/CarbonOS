"""The search model takes 1.6 GB. Opening a page must not load it, simultaneous questions share one copy, and nobody waits
while it loads."""
import asyncio
import os
import sys
import threading
import time
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
from sqlalchemy import event  # noqa: E402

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

    def test_loading_holds_neither_the_database_nor_the_service(self):
        """The first upload after a start loads the model for up to half a minute. SQLite has one writer at a time, and the
        web service one event loop: the work comes before the first INSERT and not on the loop."""
        written, seen = [], []
        event.listen(self.ServiceSession.kw["bind"], "before_cursor_execute",
                     lambda _c, _cur, sql, *_a: written.append(sql) if sql.startswith("INSERT INTO esg_rag_") else None)

        def slow(_text, *_a, **_k):
            try:
                asyncio.get_running_loop()
                on_loop = True
            except RuntimeError:
                on_loop = False
            seen.append((len(written), on_loop))
            return [0.0] * 384

        body = b"Diesel: 1200 L\n"
        for path, name in (("/api/esg/ingest", "a.txt"), ("/api/esg/extract-footprint", "b.txt")):
            written.clear(), seen.clear()
            with mock.patch.object(ingest, "compute_embedding", slow), mock.patch.object(ingest, "embedding_space", lambda: "test"):
                res = self.client.post(path, files={"file": (name, body + name.encode(), "text/plain")}, headers=auth("user-a"))
            self.assertEqual(res.status_code, 200, res.text)
            self.assertEqual(set(seen), {(0, False)}, path)
            self.assertTrue(written)

    def test_simultaneous_questions_build_one_index(self):
        from esg_rag import bilingual_retrieval, corpus_ingestion, router
        built = []

        def retriever(*_a, **_k):
            time.sleep(0.05)
            built.append(1)
            return object()

        with mock.patch.object(router, "_LAZY_COPILOT", None), \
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
