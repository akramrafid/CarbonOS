"""Writes the source manifest, the applicability matrix and the export examples from the code and a real run with the fictional company.

    .venv/bin/python docs/carbonos-v4/p07/evidence/make_evidence.py     (from the root of the repository, some seconds)
"""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tests" / "validation")]
import test_esg_p07_demo as segment  # noqa: E402  (configures the environment)
import compliance_reference as ref  # noqa: E402
from esg_rag import cbam, compliance_engine, footprint  # noqa: E402

API = "/api/esg"


def write(name, content):
    (HERE / name).parent.mkdir(exist_ok=True)
    (HERE / name).write_text(content if isinstance(content, str) else json.dumps(content, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


class Evidence(segment.SupplierSegment):
    def runTest(self):
        self.test_ten_steps()
        c, p = "contributor", self.period()
        catalogue = compliance_engine.catalogue()
        write("source-manifest.json", {**catalogue["registry"], "note": "sha256 is that of the file that was read. No text of a standard or a law is in the repository.", "sources": list(catalogue["sources"].values())})
        overview = self.call(c, "GET", f"/compliance/overview?period_id={p}")
        rows = ["# Applicability matrix of the fictional company", "", "Written by [make_evidence.py](make_evidence.py) after the ten steps of the demonstration. Fictional data. A class says what this workspace holds; it never says that a rule is met.", ""]
        for f in overview["frameworks"]:
            m = self.call(c, "GET", f"/compliance/frameworks/{f['id']}?period_id={p}")
            rows += [f"## {f['id']}", "", f"Timing: {m['timing']['state']} (counts from: {m['timing']['by']}, date {m['timing'].get('date', '-')}, in force from {m['timing'].get('start') or '-'} to {m['timing'].get('end') or '-'})", "",
                     "| Requirement | Applies | Class | Next step | Missing |", "|---|---|---|---|---|"]
            rows += [f"| {r['id']} | {r['applicability']} | {r['class']} | {r['action']} | {', '.join(r['missing']) or '-'} |" for r in m["requirements"]] + [""]
        write("applicability-matrix.md", "\n".join(rows))
        ex = self.call(c, "GET", "/compliance/demo-examples")
        site = next(f["id"] for f in self.call(c, "GET", "/facilities?limit=50")["items"] if f["name"] == ex["footprint"]["facility"])
        saved = {"cbam": self.call(c, "POST", "/compliance/cbam", {"inputs": ex["cbam"]["inputs"], "period_id": p, "record_key": "documents-example", "title": "Example for the documents"}, 201)["id"],
                 "footprint": self.call(c, "POST", "/compliance/footprints", {"inputs": {**ex["footprint"]["inputs"], "facility_id": site, "period_id": p}, "title": "Example for the documents"}, 201)["id"],
                 "package": next(r["id"] for r in self.call(c, "GET", "/compliance/records?kind=PACKAGE")["items"])}
        for name, record in saved.items():
            for form in ("json", "csv"):
                got = self.call("auditor", "GET", f"/compliance/records/{record}/export?format={form}")
                write(f"exports/{name}.{form}", got.decode("utf-8") if isinstance(got, bytes) else got)


if __name__ == "__main__":
    differences = ref.main(cbam.calculate, footprint.calculate)
    write("golden-cases.json", {"cbam_golden": [n for n, *_ in ref.CBAM_GOLDEN], "footprint_golden": [n for n, *_ in ref.FOOTPRINT_GOLDEN], "random_cbam_cases": 3000, "allowed_relative_difference": 1e-9, "differences": differences})
    result = unittest.TextTestRunner(verbosity=0).run(Evidence())
    sys.exit(bool(differences) or not result.wasSuccessful())
