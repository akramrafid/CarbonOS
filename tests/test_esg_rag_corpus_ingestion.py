"""
Phase 04B Gate C Tests (unittest): Versioned Corpus Registry, Fail-Closed SHA-256 Official Manifest,
Section/Table-Aware Chunking, Deduplication, Supersession, Failure Handling & Namespace Isolation.
"""
from __future__ import annotations

import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "inference") not in sys.path:
    sys.path.insert(0, str(ROOT / "inference"))

from pypdf import PdfWriter

from esg_rag.corpus_ingestion import (
    IngestionError,
    VersionedCorpusRegistry,
    build_default_registry,
    chunk_pdf_pages,
    inspect_official_manifest,
    normalize_for_search,
)


class TestEsgRagCorpusIngestion(unittest.TestCase):
    def test_official_manifest_reports_exact_verified_and_missing_entries(self):
        audited, coverage = inspect_official_manifest()
        self.assertEqual(len(audited), 6)
        self.assertEqual(coverage.official_expected, 6)
        self.assertEqual(coverage.official_present_verified, 2)
        self.assertFalse(coverage.is_official_complete)
        self.assertEqual(coverage.official_readiness, "PARTIAL_OFFICIAL_IPCC_ONLY")
        self.assertEqual(
            sorted(coverage.official_missing_filenames),
            [
                "Bangladesh_Updated_NDC_2021.pdf",
                "ECR_2023_Gazette_Official.pdf",
                "GHG_Protocol_Corporate_Standard.pdf",
                "GHG_Protocol_Scope2_Guidance.pdf",
            ],
        )

    def test_default_registry_ingests_two_pinned_ipcc_pdfs_and_isolates_namespaces(self):
        reg, coverage = build_default_registry(include_official=True, include_demo=True)
        self.assertEqual(coverage.official_present_verified, 2)
        self.assertIn("official_v2_1_ch1_introduction", reg.documents)
        self.assertIn("official_v2_2_ch2_stationary_combustion", reg.documents)
        self.assertEqual(reg.documents["official_v2_1_ch1_introduction"].page_count, 29)
        self.assertEqual(reg.documents["official_v2_2_ch2_stationary_combustion"].page_count, 47)

        off_chunks = reg.active_chunks(namespaces=["official"])
        self.assertGreaterEqual(len(off_chunks), 150)
        self.assertTrue(all(ch.namespace == "official" for ch in off_chunks))
        self.assertTrue(any(ch.is_table for ch in off_chunks))

        demo_chunks = reg.active_chunks(namespaces=["demo"])
        self.assertGreaterEqual(len(demo_chunks), 15)
        self.assertTrue(all(ch.namespace == "demo" for ch in demo_chunks))

        reg2, _ = build_default_registry(include_official=True, include_demo=True)
        self.assertEqual(reg.manifest_fingerprint(), reg2.manifest_fingerprint())

    def test_normalize_for_search_handles_bangla_digits_and_ipcc_numeric_grouping(self):
        raw = "সারণি ২.২: Gas/Diesel Oil default CO 2 factor is 74 100 kg/TJ (৭৪,১০০)."
        norm = normalize_for_search(raw)
        self.assertIn("2.2", norm)
        self.assertIn("CO2", norm)
        self.assertIn("74100", norm)
        self.assertIn("৭৪,১০০", raw)

    def test_idempotent_ingestion_supersession_and_permission_revocation(self):
        reg = VersionedCorpusRegistry()
        kwargs = dict(
            source_id="tenant_policy_1",
            title="Boiler Policy",
            filename="boiler_policy.md",
            issuer="Fictional Mill",
            edition="v1",
            effective_date="2025-01-01",
            year=2025,
            jurisdiction="BD-NATIONAL",
            license_ref="TENANT_PRIVATE",
            namespace="tenant_private",
            corpus="tenant_docs",
            tenant_id="org-alpha",
        )
        r1 = reg.ingest_markdown(raw_text="## Inspection\nInspect boilers every 12 months with meter log.", **kwargs)
        self.assertFalse(r1.was_duplicate)
        self.assertFalse(r1.superseded_previous_version)
        self.assertEqual(len(r1.chunks), 1)

        r2 = reg.ingest_markdown(raw_text="## Inspection\nInspect boilers every 12 months with meter log.", **kwargs)
        self.assertTrue(r2.was_duplicate)
        self.assertEqual(len(reg.active_chunks(namespaces=["tenant_private"], tenant_id="org-alpha")), 1)

        r3 = reg.ingest_markdown(
            raw_text="## Inspection\nInspect boilers every 6 months under revised v2 audit protocol.",
            **{**kwargs, "edition": "v2"},
        )
        self.assertFalse(r3.was_duplicate)
        self.assertTrue(r3.superseded_previous_version)
        self.assertEqual(len(reg.superseded_history["tenant_policy_1"]), 1)
        active = reg.active_chunks(namespaces=["tenant_private"], tenant_id="org-alpha")
        self.assertEqual(len(active), 1)
        self.assertIn("6 months", active[0].verbatim_text)

        self.assertEqual(reg.active_chunks(namespaces=["tenant_private"], tenant_id="org-beta"), [])
        self.assertTrue(reg.revoke_source("tenant_policy_1", reason="license_withdrawn"))
        self.assertEqual(reg.active_chunks(namespaces=["tenant_private"], tenant_id="org-alpha"), [])
        self.assertEqual(reg.documents["tenant_policy_1"].ingestion_status, "REVOKED")

    def test_repeated_pages_deduplicated_and_offsets_valid(self):
        page_body = "1.1 INTRODUCTION\nFossil fuel combustion emits CO2 and water vapor in energy systems."
        chunks, dedup = chunk_pdf_pages(
            pages=[(1, page_body), (2, page_body)],
            source_id="dup_test",
            document_id="dup_test",
            filename="dup.pdf",
            namespace="experimental",
            corpus="emission_factors",
            tenant_id="global_ef",
            file_sha256="a" * 64,
            edition="test",
            effective_date="2026-01-01",
            jurisdiction="GLOBAL",
            license_ref="TEST",
        )
        self.assertGreaterEqual(dedup, 1)
        self.assertEqual(len(chunks), 1)
        self.assertGreaterEqual(chunks[0].char_end, chunks[0].char_start)
        self.assertEqual(page_body[chunks[0].char_start : chunks[0].char_end].strip(), chunks[0].verbatim_text)

    def test_corrupt_empty_missing_and_sha_mismatch_pdfs_fail_closed(self):
        reg = VersionedCorpusRegistry()
        common = dict(
            source_id="bad_pdf",
            title="Bad PDF",
            issuer="Test",
            edition="2026",
            effective_date="2026-01-01",
            year=2026,
            jurisdiction="GLOBAL",
            license_ref="TEST",
            namespace="experimental",
            corpus="regulatory",
            tenant_id="global_regulatory",
        )
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            with self.assertRaises(IngestionError) as ctx_m:
                reg.ingest_pdf(pdf_path=tmp / "does_not_exist.pdf", **common)
            self.assertEqual(ctx_m.exception.code, "MISSING_FILE")

            corrupt = tmp / "corrupt.pdf"
            corrupt.write_bytes(b"%PDF-1.4\nnot-actually-valid-pdf-xref-bytes")
            with self.assertRaises(IngestionError) as ctx_c:
                reg.ingest_pdf(pdf_path=corrupt, **common)
            self.assertEqual(ctx_c.exception.code, "CORRUPT_PDF")

            blank = tmp / "scanned_blank.pdf"
            writer = PdfWriter()
            writer.add_blank_page(width=200, height=200)
            buf = io.BytesIO()
            writer.write(buf)
            blank.write_bytes(buf.getvalue())
            with self.assertRaises(IngestionError) as ctx_b:
                reg.ingest_pdf(pdf_path=blank, **common)
            self.assertEqual(ctx_b.exception.code, "SCANNED_OR_EMPTY_PDF")

            with self.assertRaises(IngestionError) as ctx_s:
                reg.ingest_pdf(pdf_path=blank, expected_sha256="f" * 64, **common)
            self.assertEqual(ctx_s.exception.code, "SHA256_MISMATCH")

    def test_pdfplumber_fallback_when_pypdf_unavailable(self):
        from unittest import mock
        from esg_rag.corpus_ingestion import OFFICIAL_CORPUS_DIR, extract_pdf_pages_strict

        ipcc_ch1 = OFFICIAL_CORPUS_DIR / "V2_1_Ch1_Introduction.pdf"
        with mock.patch.dict(sys.modules, {"pypdf": None}):
            sha, pages = extract_pdf_pages_strict(ipcc_ch1)
            self.assertEqual(len(pages), 29)
            self.assertEqual(sha, "e391cd4676d0891cd77f67d3bd76e0e6775386b468ce5ce7ebe2311a6ea1ac45")
            with tempfile.TemporaryDirectory() as td:
                corrupt = Path(td) / "corrupt.pdf"
                corrupt.write_bytes(b"%PDF-1.4\ncorrupt")
                with self.assertRaises(IngestionError) as ctx_c:
                    extract_pdf_pages_strict(corrupt)
                self.assertEqual(ctx_c.exception.code, "CORRUPT_PDF")


if __name__ == "__main__":
    unittest.main()
