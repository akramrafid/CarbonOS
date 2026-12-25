"""Plants one error at a time into a copy of the calculations and rules for meters, and checks that the tests notice it.

    .venv/bin/python tests/validation/meter_planted.py     (two minutes, six at a time; the working copy is not touched)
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
Q, F, REG, IN, V, INC, L = "meter_quality.py", "meter_flags.py", "meter_registry.py", "meter_entrance.py", "meter_views.py", "meter_incidents.py", "ledger.py"
TEN, AUTH, MEM, W, KEEP, GATE = "tenancy.py", "auth.py", "members.py", "meter_watch.py", "meter_retention.py", "../../integrations/gateway/carbonos_gateway.py"
RULES, T = "test_esg_p09_rules", "test_esg_p09_meters"
BORDER, ESCALATION, REVOCATION, LOCKS = (f"test_esg_facility_access.{c}" for c in ("Border", "Escalation", "Revocation", "TwoLocks"))
LOOKING, TROUBLE, NOTICES = (f"test_esg_p09_watch.{c}" for c in ("Looking", "Trouble", "Notices"))
STOPS, POLICIES, FILES, CERTIFICATES, NO_WAY = "test_esg_p09_stop", "test_esg_p09_retention.Policies", "test_esg_p09_retention.Files", "test_esg_p09_tls.Certificates", "test_esg_p09_tls.NoWayAround"
REGISTRY, ENTRANCE, BOOKS, SIMULATED, CASES = (f"{T}.{c}" for c in ("Registry", "Entrance", "LedgerAndMeters", "Simulation", "Incidents"))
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
    # quality and flags
    (Q, "if not low <= v * rules.scale <= high:", "if False:", "impossible values used", RULES),
    (Q, "between(a, b) is None and between(b, c) is None and between(a, c) is not None", "False", "one wrong reading of a counter spoils both sides", RULES),
    (Q, "VALID if any(a <= t < b for a, b in calibrated) else NOT_CALIBRATED", "VALID", "every meter called calibrated", RULES),
    (Q, "if s in (VALID, NOT_CALIBRATED) or", "if s != \"\" or", "impossible readings counted", RULES),
    (Q, "if b - a > rules.gap:", "if False:", "missing readings not named", RULES),
    (Q, "* 60 * SECOND > rules.step * length", "* SECOND > rules.step * length", "a jump judged by the second", RULES),
    (F, "while known and t - known[0][0] > dt.timedelta(weeks=WEEKS):", "while False:", "the past never ends", RULES),
    (F, "        if v is not None:\n            known.append((t, v))", "        pass", "nothing is ever usual", RULES),
    (F, "return [r for r in out + [run] if len(r) >= needed]", "return [r for r in out + [run] if r]", "one hour is enough for a flag", RULES),
    (F, "        if value is None:\n            continue", "        if value is None:\n            value = 0", "a missing hour ends a run", RULES),
    (F, "centre, before = median(numbers), recent[:-TOGETHER]", "centre, before = median(numbers), recent", "a fault makes itself usual", RULES),
    (F, "return self.limit is not None and min(self.noticed_high, self.noticed_low) >= OWN_FOUND", "return self.limit is not None", "a meter judged by a rule that would notice nothing there", RULES),
    (F, "        f = fitness(values, norm, scores, a)", "        f = fitness(values, norm, scores, b)", "the limit of a week taken from that week itself", RULES),
    (F, "if len(known) >= TOGETHER - 1 else None", "if known else None", "one hour stands for four", RULES),
    # registry
    (REG, "PHYSICAL_DEVICES_BLOCKED = True", "PHYSICAL_DEVICES_BLOCKED = False", "the gate for real devices open", REGISTRY),
    (REG, "if origin == SIMULATED and not principal.is_demo:", "if False:", "simulated devices in an ordinary organization", REGISTRY),
    (REG, "_assert_independent_reviewer(db, principal, row.created_by, noun=subject.lower())", "pass", "a setting approved by its author", REGISTRY),
    (REG, "        _no_circle(row.point_id, row.parent_id, tree)  # the tree", "        pass  # the tree", "two waiting settings close a circle", REGISTRY),
    (REG, "key_sha256=key_hash(key)", "key_sha256=key", "the key itself stored", REGISTRY),
    (REG, '(MeterEvent.action == "APPROVED")).filter(MeterSetting.', '(MeterEvent.action != "")).filter(MeterSetting.', "a proposed setting counts", BOOKS),
    (REG, '.status != "APPROVED":', '.status == "NEVER":', "a certificate without a checked document", BOOKS),
    # entrance
    (IN, "if key is None or not usable_key(key):", "if key is None:", "a revoked or expired key still opens", ENTRANCE),
    (IN, 'if gateway.state != "IN_SERVICE":', "if False:", "a paused gateway still sends", ENTRANCE),
    (IN, "elif unit != point.unit:", "elif False:", "MWh stored as kWh", ENTRANCE),
    (IN, "if at > now + FUTURE:", "if False:", "readings from the future", ENTRANCE),
    (IN, "if row is not None and row.content_sha256 != content:", "if False:", "a changed message called a repeat", ENTRANCE),
    (IN, "            if new == value:\n                repeated += 1", "            if True:\n                repeated += 1", "a different second value kept quiet", ENTRANCE),
    (IN, "if start <= at), False):", "), False):", "readings from before the setting", ENTRANCE),
    (IN, "    if key.public_key:", "    if key.public_key and signature:", "a signature that may be left out", ENTRANCE),
    # analysis, ledger, incidents
    (V, 'if point.origin != PHYSICAL:\n        raise', "if False:\n        raise", "a simulated meter drafts for the ledger", SIMULATED),
    (V, "if set(s.states) != {mq.VALID}:", "if False:", "a meter without certificate drafts for the ledger", BOOKS),
    (V, "or whole.total is None:", "or False:", "a month with missing days drafted", BOOKS),
    (V, "or any(x is None or x.parent_id for _, _, x in s.spans)", "", "a meter behind another drafted as supply", BOOKS),
    (V, "if rest is None else", "if False else", "parts and whole compared without readings", BOOKS),
    (V, "stop = borders[i + 1][0] if i + 1 < len(borders) else end", "stop = end", "the new ratio applied to the past, or the old one to the future", BOOKS),
    (L, "    behind = _wired_behind(db, principal, data, rec_id, supersedes_id)", "    behind = None", "a statement beats the approved wiring", BOOKS),
    (INC, "            continue  # a person has decided about exactly this", "            pass", "a decided incident comes back", CASES),
    (INC, "        if gateway not in silent and at is not None", "        if at is not None", "one incident for each meter behind a silent gateway", CASES),
    (INC, "if to not in MOVES[was] or (was in INCIDENT_CLOSED) != (action == \"reopen\"):", "if False:", "a closed incident changed without reopening", CASES),
    (INC, "        for person in makers:", "        for person in ():", "the person who set the meter up closes its incident", CASES),
    # people of single facilities
    (AUTH, "if membership.facility_access != ALL:", "if False:", "the limit to facilities never applied", BORDER),
    (AUTH, "if principal.facilities is not None and not facility:", "if False:", "lists of the whole organization open to people of one facility", BORDER),
    (AUTH, "FacilityAssignment.organization_id == org.id, FacilityAssignment.user_sub == identity.sub", "FacilityAssignment.user_sub == identity.sub", "an assignment of another organization counts here", ESCALATION),
    (TEN, "    if marked and (state.is_select or state.is_update or state.is_delete):", "    if False:", "the filter of the session switched off", LOCKS),
    (TEN, "if marked and (state.is_select or state.is_update or state.is_delete):", "if marked and state.is_select:", "changes and deletions not filtered", LOCKS),
    (MEM, "        if asked == ASSIGNED:\n            raise", "        if False:\n            raise", "an administrator said to be limited, who is not", ESCALATION),
    (MEM, "return asked or kept or usual_access(role)", "return asked or usual_access(role)", "a change of the role widens access unasked", ESCALATION),
    (MEM, "    if asked - known:", "    if False:", "a facility of another organization assigned", ESCALATION),
    (MEM, "    for facility in sorted(set(now) - asked):\n        db.delete(now[facility])", "    for facility in sorted(set(now) - asked):\n        pass", "access taken away on paper only", REVOCATION),
    # checks by a timer
    (W, "if where.archived_at is not None or not where.is_demo:", "if where.archived_at is not None:", "automatic checks in a real organization", LOOKING),
    (W, "origins=(SIMULATED,)", "origins=None", "incidents opened automatically about real meters", LOOKING),
    (W, "MeterWatch.enabled, MeterWatch.due_at == due, free).values(", "MeterWatch.enabled, MeterWatch.due_at == due).values(", "two workers take the same facility", TROUBLE),
    (W, "MeterWatch.lease_by == worker, MeterWatch.due_at == due).values(", "MeterWatch.due_at == due).values(", "a worker that lost its place finishes all the same", TROUBLE),
    (W, "return slot + every * (max(0, (now - slot) // every) + 1)", "return slot + every", "every missed check made up for, one after another", "test_esg_p09_watch.Rhythm"),
    (W, "* 2 ** min(w.failures, 10), BACKOFF_MOST)", ", BACKOFF_MOST)", "a broken facility tried at full speed for ever", TROUBLE),
    (W, "            db.rollback()\n            _failed(", "            _failed(", "half of a failed check stays", TROUBLE),
    (W, 'if error == "STOPPED":', "if False:", "an orderly stop called a failure", STOPS),
    (W, "        if RANK[i.severity] < least:\n            continue", "", "notices nobody asked for", NOTICES),
    (W, 'state="HELD_BACK" if quiet else "WAITING"', 'state="WAITING"', "the same notice again and again", NOTICES),
    (W, 'if n.attempts + 1 >= SEND_TRIES else', "if False else", "a notice tried for ever", NOTICES),
    ("stopping.py", "class Stop:", "import threading\n\n\nclass Stop(threading.Event):\n    def on_signals(self):\n        for name in (signal.SIGINT, signal.SIGTERM):\n            signal.signal(name, lambda *_: self.set())\n\n\nclass _Old:", "a process that waits for itself when it is stopped", STOPS),
    # retention
    (KEEP, '    _assert_independent_reviewer(db, principal, p.created_by, noun="retention policy")', "    pass", "a policy approved by its author", POLICIES),
    (KEEP, "    if approve and not principal.is_demo:", "    if False:", "a policy in force in a real organization", POLICIES),
    (KEEP, "keep is not None and (archive is None or keep <= archive)", "False", "readings past their time before they were copied", POLICIES),
    (KEEP, "rule.keep_days is not None and not rule.hold:", "rule.keep_days is not None:", "a hold that holds nothing", POLICIES),
    (KEEP, "q.order_by(Reading.point_id, Reading.at)", "q.order_by(Reading.at.desc())", "the same readings give another file", FILES),
    (KEEP, "since, until = _until(db, org, facility.id) or _day(meter_time.stored(first)), cut", "since, until = _day(meter_time.stored(first)), cut", "a gap between two files", FILES),
    # the encrypted way
    (GATE, "self.tls = ssl.create_default_context(cafile=ca)", "self.tls = ssl._create_unverified_context(cafile=ca)", "a gateway that believes every certificate", CERTIFICATES),
    (GATE, 'if at.scheme != "https":', "if False:", "a gateway that sends its key over an open line", NO_WAY),
    ("meter_router.py", 'if os.getenv("ESG_ENV") == "production" and request.url.scheme != "https":', "if False:", "an entrance that takes an open line in production", NO_WAY),
]


def run(folder: Path, tests: str) -> bool:
    env = {**os.environ, "PYTHONPATH": str(folder / "inference")}
    return subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest", tests], cwd=folder / "tests", env=env, capture_output=True).returncode == 0


def plant(case):
    name, right, wrong, meaning, tests = case
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for part in ("inference/esg_rag", "inference/carbon_monitoring", "inference/esg_migrations", "integrations/gateway"):
            shutil.copytree(ROOT / part, folder / part, ignore=shutil.ignore_patterns("__pycache__"))
        for file in (ROOT / "inference").glob("*.json"):
            shutil.copy(file, folder / "inference")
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
