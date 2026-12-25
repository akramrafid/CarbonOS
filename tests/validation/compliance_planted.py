"""Plants one error at a time into a copy of the P07 calculations and rules, and checks that the tests notice it.

    .venv/bin/python tests/validation/compliance_planted.py     (about half a minute; the working copy is not touched)
"""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLANTED = [  # file, right, wrong, what it would mean
    ("cbam.py", "code.startswith(EXCEPT)", "False", "ferro-silicon and scrap would be CBAM goods"),
    ("cbam.py", 'sector in ("aluminium", "hydrogen")', 'sector in ("aluminium",)', "hydrogen would count its electricity"),
    ("cbam.py", 'not code.startswith("2601")', "True", "iron ore would lose its electricity"),
    ("cbam.py", "value * (1 + pct / 100)", "value", "default values without the mark-up"),
    ("cbam.py", "min(year, 2028)", "2026", "the mark-up would never rise"),
    ("cbam.py", 'd = (attributed + carried["direct"]) * share', "d = attributed * share", "purchased steel would count as nothing"),
    ("cbam.py", 'if s["indirect"] else 0.0) * share', ") * share", "electricity of steel goods would be counted"),
    ("cbam.py", "- (p.get(\"heat_out_t\") or 0)", "+ (p.get(\"heat_out_t\") or 0)", "exported heat added"),
    ("cbam.py", "max(0.0, direct", "(direct", "negative emissions"),
    ("cbam.py", "units += tonnes * content", "units += tonnes", "clinker content ignored"),
    ("cbam.py", "gap > RECONCILE_PCT", "gap > 100", "processes need not add up to the installation"),
    ("cbam.py", 'bad("SOURCE_MISSING", field="direct", **at)', "pass", "figures without a source"),
    ("cbam.py", 'bad("QUANTITY_MISSING", **here)\n            elif', "pass\n            elif", "goods without a quantity"),
    ("footprint.py", 's["facility_kg"] * mine / total', 's["facility_kg"]', "the whole factory in one product"),
    ("footprint.py", 'bad("NO_ALLOCATION_RULE", "rule", **at)', "pass", "sharing without a rule"),
    ("footprint.py", 'bad("COUNTED_TWICE", "activity_types", **at, other=covered[t], activity=t)', "pass", "emissions counted twice"),
    ("footprint.py", 'bad("ACTIVITY_NOT_COVERED", "stages", activity=t)', "pass", "a forgotten source stays silent"),
    ("footprint.py", 'bad("FACTOR_MISSING", "factor", **at)', "pass", "a missing factor"),
    ("footprint.py", 'bad("UNIT_MISMATCH", "factor_unit", **at)', "pass", "a factor per piece used for kilograms"),
    ("compliance_engine.py", '"ENDED" if end and day > end else ', "", "a replaced standard would still be asked for"),
    ("compliance_engine.py", '"EARLY_USE" if framework["early_use"] else "NOT_YET"', '"IN_FORCE"', "a future standard would already be an obligation"),
    ("compliance_engine.py", 'if not req["verified"]:', "if False:", "an unread text would be treated as read"),
    ("compliance_engine.py", '"MET" if ctx["answer_review"] == "REVIEWED" else "UNREVIEWED"', '"MET"', "an entry nobody checked would support a disclosure"),
    ("compliance_engine.py", 'd["status"] == "APPROVED"', "True", "a document nobody approved would be evidence"),
    ("compliance_engine.py", 'if req.get("outside"):', "if False:", "a task for a verifier would look like a software task"),
    ("compliance_engine.py", 'if "BLOCKED" in states:', "if False:", "a blocked calculation would look like a gap"),
    ("supplier_checks.py", '"EVIDENCE_MISSING", ', "", "a claim without evidence could be accepted"),
    ("supplier_checks.py", 'l.get("unit") != item["unit"]', "False", "other units accepted"),
    ("supplier_checks.py", "first < start or last > end", "False", "another year accepted"),
    ("supplier_checks.py", 'd is None or d.get("revoked")', "False", "withdrawn documents accepted"),
    ("supplier_checks.py", 'l.get("verification") != "third_party"', "False", "claims shown without a remark"),
]


def noticed(case):
    name, right, wrong, _ = case
    source = (ROOT / "inference/esg_rag" / name).read_text(encoding="utf-8")
    assert source.count(right) >= 1, f"{name}: {right!r} is not there any more"
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "inference").mkdir()
        shutil.copytree(ROOT / "inference/esg_rag", Path(d) / "inference/esg_rag", ignore=shutil.ignore_patterns("__pycache__", "demo_fixture", "*.pdf", "chroma*"))
        for p in (ROOT / "inference").iterdir():
            if p.name not in ("esg_rag", "__pycache__"):
                (Path(d) / "inference" / p.name).symlink_to(p)
        (Path(d) / "inference/esg_rag/demo_fixture").symlink_to(ROOT / "inference/esg_rag/demo_fixture")
        shutil.copytree(ROOT / "tests/validation", Path(d) / "tests/validation", ignore=shutil.ignore_patterns("__pycache__"))
        for t in ("esg_harness.py", "test_esg_p07_engines.py"):
            shutil.copy(ROOT / "tests" / t, Path(d) / "tests")
        (Path(d) / "inference/esg_rag" / name).write_text(source.replace(right, wrong), encoding="utf-8")
        run = subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest", "tests/test_esg_p07_engines.py"], cwd=d, capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        return run.returncode != 0 and ("FAILED" in run.stderr), run.stderr[-400:]


if __name__ == "__main__":
    unchanged = ("cbam.py", "METHOD = ", "METHOD = ", "")
    assert not noticed(unchanged)[0] and "OK" in noticed(unchanged)[1], noticed(unchanged)[1]
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(noticed, PLANTED))
    for case, (ok, tail) in zip(PLANTED, results):
        print("noticed" if ok else "MISSED ", case[0], "-", case[3], "" if ok else "\n" + tail)
    print(f"{sum(ok for ok, _ in results)} of {len(PLANTED)} planted errors noticed")
    sys.exit(not all(ok for ok, _ in results))
