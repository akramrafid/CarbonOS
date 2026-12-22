#!/usr/bin/env python3
"""Check an exported CarbonOS audit chain without CarbonOS. Standard library only.

    curl .../api/esg/audit-events/export -H "Authorization: Bearer ..." -o chain.json
    python scripts/verify_audit_chain.py chain.json [locked_report.json ...]

Written separately from inference/esg_rag/audit_chain.py so that one mistake cannot hide in both.
Exit code 0: every event is intact, in order, and each given report recorded a chain head found in this chain.
"""
import hashlib
import json
import sys

HASHED = ("action", "actor_sub", "chain_seq", "created_at", "data", "entity_id", "entity_type", "hash_version",
          "organization_id", "prev_hash")


def check(export):
    heads, previous = {0: "0" * 64}, "0" * 64
    for position, ev in enumerate(export["events"], start=1):
        if ev["organization_id"] != export["organization_id"]:
            return heads, f"event {position}: belongs to another organization"
        if ev["chain_seq"] != position:
            return heads, f"position {position}: found event {ev['chain_seq']} (missing, inserted or reordered)"
        if ev["prev_hash"] != previous:
            return heads, f"event {position}: does not link to the event before it"
        text = json.dumps({k: ev[k] for k in HASHED}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        previous = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if previous != ev["event_hash"]:
            return heads, f"event {position}: content does not match its hash"
        heads[position] = previous
    return heads, None


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    with open(argv[0], encoding="utf-8") as f:
        export = json.load(f)
    heads, problem = check(export)
    print(problem or f"{len(export['events'])} events intact; head {heads[max(heads)]}")
    ok = problem is None
    for path in argv[1:]:
        with open(path, encoding="utf-8") as f:
            head = json.load(f).get("audit_chain_head")
        match = bool(head) and heads.get(head["sequence"]) == head["event_hash"]
        print(f"{path}: " + ("recorded head found in the chain" if match else
                             "no chain head recorded (locked before 1.4)" if not head else "RECORDED HEAD NOT IN CHAIN"))
        ok = ok and match
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
