"""Database statements per request of the document service, on the demonstration fixture.
    .venv/bin/python docs/carbonos-v4/p04/evidence/performance/count_queries.py"""
import json
import sys
import unittest
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.engine import Engine

sys.path.insert(0, str(Path(__file__).resolve().parents[5] / "tests"))
from test_esg_demo_fixture import API, TestDemoFixture as Fixture  # noqa: E402

seen = []
event.listen(Engine, "before_cursor_execute", lambda conn, cur, statement, *a: seen.append(statement))


class Count(Fixture):
    def runTest(self):
        docs = self.client.get(f"{API}/evidence-documents", headers=self.as_("auditor")).json()["items"]
        out = {"documents_in_the_list": len(docs)}
        for name, method, path, body in (("document list", "GET", "evidence-documents", None), ("one document", "GET", f"evidence-documents/{docs[0]['id']}", None),
                                         ("Copilot: value from a table", "POST", "copilot/ask", {"query": "What is the net calorific value of Jet Kerosene?"}),
                                         ("Copilot: change of Scope 2", "POST", "copilot/ask", {"query": "Why did Scope 2 emissions change this month?"}),
                                         ("Copilot: documents waiting", "POST", "copilot/ask", {"query": "Which evidence documents are waiting for review?"})):
            for _ in range(2):  # the second time, when nothing has to be prepared
                seen.clear()
                res = self.client.request(method, f"{API}/{path}", json=body, headers=self.as_("auditor"))
                self.assertEqual(res.status_code, 200, res.text)
            out[name] = len(seen)
        print(json.dumps(out, indent=1))


if __name__ == "__main__":
    unittest.TextTestRunner(verbosity=0).run(Count())
