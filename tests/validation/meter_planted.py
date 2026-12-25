"""Plants one error at a time into a copy of the calculations and rules for meters, and checks that the tests notice it.

    .venv/bin/python tests/validation/meter_planted.py     (under a minute, six at a time; the working copy is not touched)
"""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENERGY = "test_esg_p09_energy"
E = "meter_energy.py"
PLANTED = [  # file, right, wrong, what it would mean, where it should be noticed
    (E, "amount = (after - before) * scale", "amount = after - before", "the transformer ratio forgotten", ENERGY),
    (E, "around = amount + D(10) ** digits * scale", "around = amount + (D(10) ** digits - 1) * scale", "one unit lost each time a counter passes its end", ENERGY),
    (E, "return None, \"COUNTER_FELL\"", "return D(0), \"\"", "a reset counter read as no use", ENERGY),
    (E, "x * HOUR <= most * length", "x * HOUR <= most * length * 4", "impossible amounts accepted", ENERGY),
    (E, "return (amount, \"\") if possible(amount) else (None, \"MORE_THAN_POSSIBLE\")", "return amount, \"\"", "no upper limit at all", ENERGY),
    (E, "wide = t1 - t0 > gap", "wide = False", "a line drawn across every gap", ENERGY),
    (E, "wide = t1 - t0 > gap", "wide = t1 - t0 >= gap", "the usual distance treated as a gap", ENERGY),
    (E, "if amount is None or (wide and not inside):", "if amount is None or wide:", "the counter's amount across a gap thrown away", ENERGY),
    (E, "if amount is None or (wide and not inside):", "if amount is None:", "use inside a gap spread evenly over the hours", ENERGY),
    (E, "* scale * (b - a) / (2 * HOUR)", "* scale * (b - a) / HOUR", "power counted double", ENERGY),
    (E, "(first + last) * scale", "(first + first) * scale", "steps instead of lines between readings", ENERGY),
    (E, "amount * (b - a) / (t1 - t0)", "amount", "the same amount in every hour it touches", ENERGY),
    (E, "return self.known.quantize(STEP) if self.complete else None", "return self.known.quantize(STEP)", "a total although time is missing", ENERGY),
    (E, "(self.known * HOUR / self.measured)", "(self.known * HOUR / (self.end - self.start))", "missing time read as standstill in the average", ENERGY),
    (E, "whole = [p for p in parts if p.complete]", "whole = [p for p in parts if p.measured]", "a peak from a part of a quarter of an hour", ENERGY),
    (E, "(kwh * kwh + kvarh * kvarh).sqrt()", "kwh + kvarh", "apparent power added as numbers", ENERGY),
    (E, "if any(p is None for p in pcts):\n        return None", "pcts = [p or D(0) for p in pcts]", "an unknown accuracy read as perfect", ENERGY),
    (E, "ENOUGH = D(\"0.99\")", "ENOUGH = D(\"0.9\")", "a bill judged with a tenth of the time missing", ENERGY),
    (E, "or not calibrated:", "or False:", "a judgement from a meter without a valid certificate", ENERGY),
    (E, "missing = bill * (1 - meter.share)", "missing = D(0)", "missing time held against the bill", ENERGY),
    (E, "agrees = -(allowed + missing) <= difference <= allowed", "agrees = abs(difference) <= allowed + missing", "missing time excuses a meter that shows more", ENERGY),
    (E, "if a < b and t1 - t0 <= gap:", "if a < b:", "a machine that was silent called running", ENERGY),
    (E, "missing(done, end, \"NO_READING\")", "pass", "the end of the time not named as missing", ENERGY),
    (E, "(moment - EPOCH) // dt.timedelta(microseconds=1)", "(moment - EPOCH) // dt.timedelta(seconds=1) * SECOND", "times cut to whole seconds", ENERGY),
]


def run(folder: Path, tests: str) -> bool:
    env = {**os.environ, "PYTHONPATH": str(folder / "inference")}
    return subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest", tests], cwd=folder / "tests", env=env, capture_output=True).returncode == 0


def plant(case):
    name, right, wrong, meaning, tests = case
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for part in ("inference/esg_rag", "inference/carbon_monitoring", "inference/esg_migrations"):
            shutil.copytree(ROOT / part, folder / part, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "tests", folder / "tests", ignore=shutil.ignore_patterns("__pycache__", "e2e", "js"))
        file = folder / "inference/esg_rag" / name
        text = file.read_text()
        if text.count(right) != 1:
            return meaning, "NOT PLANTED: the text to change was found %d times" % text.count(right)
        file.write_text(text.replace(right, wrong))
        return meaning, "missed" if run(folder, tests) else "noticed"


def main():
    controls = {tests: plant((E, "VERSION = ", "VERSION = ", "", tests))[1] for tests in {p[4] for p in PLANTED}}
    if set(controls.values()) != {"missed"}:
        print("the tests fail without any planted error, so noticing one means nothing:", controls)
        return True
    with ThreadPoolExecutor(6) as pool:
        out = list(pool.map(plant, PLANTED))
    for meaning, result in out:
        print(f"{result:8} {meaning}")
    noticed = sum(r == "noticed" for _, r in out)
    print(f"{noticed} of {len(out)} noticed")
    return noticed != len(out)


if __name__ == "__main__":
    sys.exit(main())
