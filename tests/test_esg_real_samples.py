"""
Track 2A: Real Utility Bill Intake Guard & Extraction Accuracy Harness.
- Always validates PII redaction detection and sidecar schema rules (even when 0 samples exist).
- Discovers real redacted bill + .expected.yaml pairs under tests/fixtures/real_samples/;
  skips extraction accuracy when 0 samples exist rather than inventing synthetic bills.
"""
import os
import re
import sys
import unittest
from decimal import Decimal
from pathlib import Path

import yaml

INFERENCE_DIR = os.path.join(os.path.dirname(__file__), "..", "inference")
if INFERENCE_DIR not in sys.path:
    sys.path.insert(0, INFERENCE_DIR)

from esg_rag import bill_extract as bx  # noqa: E402
from esg_rag import bill_profiles as bp  # noqa: E402
from esg_rag.ingest import extract_text_from_file  # noqa: E402

REAL_SAMPLES_DIR = Path(__file__).resolve().parent / "fixtures" / "real_samples"

_PII_PATTERNS = (
    ("bd_phone", re.compile(r"(?:\+?880[-\s]?|(?<!\d)0)1[3-9]\d{2}[-\s]?\d{6}(?!\d)")),
    ("nid_number", re.compile(r"(?i)\b(?:nid|national\s+id)\s*(?:no\.?\s*:?|number\s*:?|:)?\s*\d{10}(?:\d{3}|\d{7})?\b")),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
)


def find_unredacted_pii(text: str) -> list:
    findings = []
    for label, pattern in _PII_PATTERNS:
        if pattern.search(text or ""):
            findings.append(label)
    return findings


def validate_sidecar(data: dict) -> list:
    errors = []
    if not isinstance(data, dict):
        return ["sidecar must be a YAML mapping"]
    if data.get("redacted_pii") is not True:
        errors.append("redacted_pii must be explicitly set to true")
    for req in ("utility", "profile_key", "period_start", "period_end"):
        if not str(data.get(req) or "").strip():
            errors.append(f"missing required field: {req}")
    params = data.get("parameters")
    if not isinstance(params, dict) or not params:
        errors.append("parameters must be a non-empty mapping of parameter_key -> expected value")
    return errors


class RealUtilityBillSamplesTest(unittest.TestCase):
    def test_pii_guard_and_sidecar_validator(self):
        self.assertIn("bd_phone", find_unredacted_pii("Contact: +8801712345678"))
        self.assertIn("nid_number", find_unredacted_pii("NID No: 1234567890123"))
        self.assertIn("email", find_unredacted_pii("Billing email: owner@factory.com"))
        self.assertEqual(find_unredacted_pii("DESCO Account: [REDACTED-ACC] Peak 12,500 kWh"), [])

        self.assertTrue(validate_sidecar({"utility": "DESCO"}))
        self.assertTrue(
            validate_sidecar({
                "redacted_pii": False,
                "utility": "DESCO",
                "profile_key": "desco-electricity-ht",
                "period_start": "2026-01-01",
                "period_end": "2026-01-31",
                "parameters": {"energy.kwh.total": "12500"},
            })
        )
        self.assertEqual(
            validate_sidecar({
                "redacted_pii": True,
                "utility": "DESCO",
                "profile_key": "desco-electricity-ht",
                "period_start": "2026-01-01",
                "period_end": "2026-01-31",
                "parameters": {"energy.kwh.total": "12500"},
            }),
            [],
        )

    def test_real_utility_bill_samples_extract_accurately(self):
        sidecars = sorted(REAL_SAMPLES_DIR.rglob("*.expected.yaml")) if REAL_SAMPLES_DIR.is_dir() else []
        if not sidecars:
            self.skipTest("0 real redacted utility bills present in tests/fixtures/real_samples/; see README.md")

        profiles = [(p["profile_key"], p) for p in bp.repo_profiles() if isinstance(p, dict)]
        for sidecar_path in sidecars:
            meta = yaml.safe_load(sidecar_path.read_text(encoding="utf-8"))
            self.assertEqual(validate_sidecar(meta), [], f"Invalid sidecar {sidecar_path}")
            stem = sidecar_path.name[: -len(".expected.yaml")]
            bill_file = next(
                (sidecar_path.with_name(stem + ext) for ext in (".pdf", ".png", ".jpg", ".jpeg", ".txt")
                 if sidecar_path.with_name(stem + ext).is_file()),
                None,
            )
            self.assertIsNotNone(bill_file, f"Missing bill document for sidecar {sidecar_path}")

            pages = extract_text_from_file(str(bill_file), bill_file.name)
            full_text = "\n".join(p["text"] for p in pages)
            self.assertEqual(find_unredacted_pii(full_text), [], f"Unredacted PII found in {bill_file}")

            layout = {"source": "pdf_text", "pages": [{"lines": p["text"].splitlines()} for p in pages]}
            doc = bx.document_from_layout(layout)
            status, matched = bx.detect(doc, profiles)
            self.assertEqual(status, "MATCHED", f"Expected profile match for {bill_file}, got {status}")
            self.assertIn(meta["profile_key"], matched)

            target_prof = next(p for pk, p in profiles if pk == meta["profile_key"])
            rows = bx.extract(doc, target_prof)
            by_key = {r.key: r.value for r in rows if r.key}
            for param_key, expected_val in meta["parameters"].items():
                self.assertIn(param_key, by_key, f"{param_key} not extracted from {bill_file}")
                try:
                    self.assertEqual(Decimal(str(by_key[param_key])), Decimal(str(expected_val)))
                except Exception:
                    self.assertEqual(str(by_key[param_key]), str(expected_val))


if __name__ == "__main__":
    unittest.main()
