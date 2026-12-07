"""
Track 2B: Verbatim Official PDF Corpus Pipeline Tests.
- Rejects tampered PDFs whose SHA-256 differs from manifest.json.
- Verifies valid official PDFs ingest with verbatim=True, file_sha256, and 1-based page numbers,
  and retrieve cleanly in non-demo production mode while agent-authored summaries stay excluded.
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inference"))

from esg_rag.hybrid_retriever import hybrid_retrieve, reset_bm25_cache  # noqa: E402
from esg_rag.reembed_corpus import load_official_pdf_records  # noqa: E402


def _make_text_pdf(text: str) -> bytes:
    """Minimal valid single-page PDF with real extractable text for pdfplumber."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("latin-1")
    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        b"4 0 obj\n<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode())
    out.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode())
    return bytes(out)


class OfficialCorpusPipelineTest(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="esg-official-pdf-"))
        self.official_dir = self.tmp_dir / "official"
        self.store_dir = self.tmp_dir / "store"
        self.official_dir.mkdir(parents=True)
        self.store_dir.mkdir(parents=True)
        reset_bm25_cache()

    def tearDown(self):
        reset_bm25_cache()
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_tampered_official_pdf_raises_sha256_mismatch(self):
        pdf_bytes = _make_text_pdf("Official ECR 2023 Effluent Treatment Plant Requirement")
        (self.official_dir / "Official_ECR_2023.pdf").write_bytes(pdf_bytes)
        manifest_path = self.official_dir / "manifest.json"
        manifest_path.write_text(
            json.dumps({
                "documents": [{
                    "filename": "Official_ECR_2023.pdf",
                    "corpus": "regulatory",
                    "tenant_id": "global_regulatory",
                    "publisher": "MoEFCC",
                    "year": 2023,
                    "source_url": "http://doe.gov.bd/ecr2023.pdf",
                    "sha256": "f" * 64,
                }]
            }),
            encoding="utf-8",
        )
        with self.assertRaises(ValueError) as ctx:
            load_official_pdf_records(manifest_path=manifest_path, official_dir=self.official_dir, strict_hash=True)
        self.assertIn("SHA-256 mismatch", str(ctx.exception))

    def test_official_pdf_ingests_verbatim_and_retrieves_in_non_demo_production_mode(self):
        pdf_bytes = _make_text_pdf("Bangladesh ECR 2023 gazette textile dyeing effluent mandate")
        pdf_sha = hashlib.sha256(pdf_bytes).hexdigest()
        (self.official_dir / "ECR_2023_Gazette_Official.pdf").write_bytes(pdf_bytes)
        manifest_path = self.official_dir / "manifest.json"
        manifest_path.write_text(
            json.dumps({
                "documents": [{
                    "filename": "ECR_2023_Gazette_Official.pdf",
                    "corpus": "regulatory",
                    "tenant_id": "global_regulatory",
                    "publisher": "MoEFCC",
                    "year": 2023,
                    "source_url": "http://doe.gov.bd/ecr2023.pdf",
                    "sha256": pdf_sha,
                }]
            }),
            encoding="utf-8",
        )

        with mock.patch.dict(os.environ, {"CHROMA_PERSIST_DIR": str(self.store_dir)}):
            from esg_rag.ingest import compute_embedding, embedding_space
            records = load_official_pdf_records(
                manifest_path=manifest_path,
                official_dir=self.official_dir,
                strict_hash=True,
            )
            reg_recs = list(records["regulatory"])
            self.assertEqual(len(reg_recs), 1)
            meta = reg_recs[0]["metadata"]
            self.assertTrue(meta["verbatim"])
            self.assertTrue(meta["is_official"])
            self.assertEqual(meta["page"], 1)
            self.assertEqual(meta["file_sha256"], pdf_sha)

            # Mix with an agent-authored summary chunk; production retrieval must return ONLY the official chunk.
            agent_text = "Agent summary ECR 2023 textile dyeing effluent"
            reg_recs.append({
                "id": "agent_md_0",
                "document": agent_text,
                "vector": compute_embedding(agent_text),
                "metadata": {
                    "embedding_space": embedding_space(),
                    "filename": "bangladesh_climate_regulatory.md",
                    "tenant_id": "global_regulatory",
                    "corpus": "regulatory",
                    "verbatim": False,
                    "is_official": False,
                    "page": 1,
                },
            })
            (self.store_dir / "fallback_regulatory.json").write_text(json.dumps(reg_recs), encoding="utf-8")
            reset_bm25_cache()

            res = hybrid_retrieve(
                "Bangladesh ECR 2023 gazette textile dyeing effluent",
                corpus="regulatory",
                tenant_id="prod-org-1",
                top_k=5,
                min_confidence=0.1,
            )
            filenames = [c.filename for c in res["chunks"]]
            self.assertIn("ECR_2023_Gazette_Official.pdf", filenames)
            self.assertNotIn("bangladesh_climate_regulatory.md", filenames)
            citation = res["chunks"][0].to_citation()
            self.assertEqual(citation["source"], "ECR_2023_Gazette_Official.pdf")
            self.assertEqual(citation["page"], 1)
            self.assertEqual(citation["file_sha256"], pdf_sha)


if __name__ == "__main__":
    unittest.main()
