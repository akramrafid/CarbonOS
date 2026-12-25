"""
Where notices go. There is one place, a file on this computer, for tests and demonstrations.

Mail, telephone messages and web addresses do not exist here: nobody has authorized them. Whoever adds one adds a function to SINKS and
its name to meter_tables.SINKS, with a migration, so that it cannot happen by a setting. A receiver may get a notice twice after a
crash; the `id` is the same then.
"""
import json
import os
from pathlib import Path

from . import document_store

TEST_FILE = Path(os.getenv("ESG_NOTICE_TEST_FILE") or document_store.UPLOADS_DIR.parent / "notices-test.jsonl")


def test_file(message: dict) -> None:
    TEST_FILE.parent.mkdir(parents=True, exist_ok=True)
    line = (json.dumps(message, ensure_ascii=False, sort_keys=True) + "\n").encode()
    with open(TEST_FILE, "ab", buffering=0) as f:  # one write: two workers never mix their lines
        f.write(line)
        os.fsync(f.fileno())


SINKS = {"TEST_SINK": test_file}
