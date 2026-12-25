"""P09, gate G00-A: the meter code reaches nobody, and no part of the platform speaks to the old device service."""
import ast
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTGOING = {"requests", "httpx", "aiohttp", "urllib", "http", "socket", "websocket", "websockets", "paho", "serial", "ftplib", "smtplib", "subprocess", "blynklib"}


class NoWayOut(unittest.TestCase):
    def test_meter_modules_import_nothing_that_can_connect(self):
        files = [*sorted((ROOT / "inference/esg_rag").glob("meter_*.py")), ROOT / "inference/esg_rag/notice_sink.py", ROOT / "inference/esg_rag/stopping.py"]
        self.assertTrue(files)
        for f in files:
            for node in ast.walk(ast.parse(f.read_text())):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else []
                self.assertFalse({n.split(".")[0] for n in names} & OUTGOING, f"{f.name} imports {names}")

    def test_no_code_or_setting_names_the_old_device_service(self):
        files = subprocess.run(["git", "ls-files", "*.py", "*.js", "*.jsx", "*.ts", "*.tsx", "*.mjs", "*.json", "*.yml", "*.yaml", "*.toml", "*.ino", "*.env*", "*requirements*.txt", "Dockerfile*"],
                               cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
        self.assertGreater(len(files), 300)
        named = [f for f in files if not f.startswith(("tests/", "docs/", "scripts/")) and re.search(r"blynk", (ROOT / f).read_text(errors="ignore"), re.I)]
        self.assertEqual(named, [])


if __name__ == "__main__":
    unittest.main()
