"""
Re-embedding & Ingestion Migration Script for CarbonOS ESG Knowledge Base.
Ingests the authoritative corpus using structure-aware chunking and records:
publisher, year, version, license, scope, fuel, gas, region, language, and collection metadata.
"""
import hashlib
import os
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from .config import (
    CHROMA_PERSIST_DIR,
    get_chroma_persist_dir,
    EMBEDDING_MODEL,
    CORPUS_REGULATORY,
    CORPUS_EMISSION_FACTORS,
    CORPUS_TENANT_DOCS,
    VALID_CORPORA
)
from .chunker import structure_aware_chunk
from .ingest import chunk_text, compute_embedding, embedding_space, extract_text_from_file, get_chroma_client
from .hybrid_retriever import reset_bm25_cache

CORPUS_DIR = Path(__file__).resolve().parent / "corpus"
OFFICIAL_CORPUS_DIR = CORPUS_DIR / "official"
OFFICIAL_MANIFEST = OFFICIAL_CORPUS_DIR / "manifest.json"

DOC_CATALOG = [
    {
        "filename": "ghg_protocol_standards.md",
        "corpus": CORPUS_REGULATORY,
        "tenant_id": "global_regulatory",
        "metadata": {
            "publisher": "World Resources Institute (WRI) & WBCSD",
            "year": 2015,
            "version": "Corporate Standard / Scope 2 Guidance",
            "license": "Project summary; no rights in the originals",
            "region": "GLOBAL"
        }
    },
    {
        "filename": "ipcc_2006_combustion_and_ar6_gwp.md",
        "corpus": CORPUS_EMISSION_FACTORS,
        "tenant_id": "global_ef",
        "metadata": {
            "publisher": "Intergovernmental Panel on Climate Change (IPCC)",
            "year": 2021,
            "version": "2006 Guidelines Vol 2 / AR6 WG1 Ch 7",
            "license": "Project summary; no rights in the originals",
            "region": "GLOBAL"
        }
    },
    {
        "filename": "bangladesh_climate_regulatory.md",
        "corpus": CORPUS_REGULATORY,
        "tenant_id": "global_regulatory",
        "metadata": {
            "publisher": "Ministry of Environment, Forest and Climate Change (MoEFCC) / BERC",
            "year": 2023,
            "version": "ECR 2023 (S.R.O. 53) / Updated NDC 2021",
            "license": "Project summary; no rights in the originals",
            "region": "BD-NATIONAL"
        }
    },
    {
        "filename": "bd_grid_methodology.md",
        "corpus": CORPUS_EMISSION_FACTORS,
        "tenant_id": "global_ef",
        "metadata": {
            "publisher": "CarbonOS Research & Engineering",
            "year": 2026,
            "version": "Methodology Note v2.0 (factors/bd_grid)",
            "license": "Project summary; no rights in the originals",
            "region": "BD-NATIONAL"
        }
    },
    {
        "filename": "dexterity_textiles_demo.md",
        "corpus": CORPUS_TENANT_DOCS,
        "tenant_id": "demo_tenant",  # Strictly quarantined to demo tenant
        "metadata": {
            "publisher": "Dexterity Textiles Ltd (Fictional Demo)",
            "year": 2026,
            "version": "Q2 2026 Sample Logbook",
            "license": "FICTIONAL_DEMO_DATA: NOT AUDITED",
            "region": "BD-DEPZ"
        }
    }
]


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_official_pdf_records(
    manifest_path: Path = OFFICIAL_MANIFEST,
    official_dir: Path = OFFICIAL_CORPUS_DIR,
    strict_hash: bool = True,
) -> Dict[str, List[Dict[str, Any]]]:
    """Ingest verbatim official PDFs listed in manifest.json with fail-closed SHA-256 verification."""
    records_by_corpus: Dict[str, List[Dict[str, Any]]] = {c: [] for c in VALID_CORPORA}
    if not manifest_path.is_file():
        return records_by_corpus

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in manifest.get("documents", []):
        filename = entry["filename"]
        base_dir = official_dir / "licensed" if entry.get("licensed") else official_dir
        pdf_path = base_dir / filename
        if not pdf_path.is_file():
            continue

        actual_sha = _file_sha256(pdf_path)
        expected_sha = (entry.get("sha256") or "").strip().lower()
        if strict_hash and expected_sha and actual_sha != expected_sha:
            raise ValueError(
                f"SHA-256 mismatch for official PDF '{filename}': expected {expected_sha}, got {actual_sha}"
            )

        pages = extract_text_from_file(str(pdf_path), filename)
        if not pages:
            raise ValueError(f"No extractable text found in official PDF '{filename}'")

        chunks = chunk_text(pages, chunk_size=900, overlap=120)
        target_corpus = entry["corpus"]
        if target_corpus not in records_by_corpus:
            raise ValueError(f"Invalid corpus '{target_corpus}' for official PDF '{filename}'")

        for ch in chunks:
            ch_meta = {
                "embedding_space": embedding_space(),
                "filename": filename,
                "publisher": entry.get("publisher", ""),
                "year": entry.get("year"),
                "version": entry.get("version", ""),
                "scope": entry.get("scope", "general"),
                "fuel": entry.get("fuel", "all"),
                "gas": entry.get("gas", "all"),
                "region": entry.get("region", "GLOBAL"),
                "language": entry.get("language", "en"),
                "page": ch["page_number"],
                "section": f"Page {ch['page_number']}",
                "license": entry.get("license", ""),
                "tenant_id": entry.get("tenant_id", "global_regulatory"),
                "corpus": target_corpus,
                "source_url": entry.get("source_url", ""),
                "file_sha256": actual_sha,
                "verbatim": True,
                "is_official": True,
            }
            vec = compute_embedding(ch["content"])
            records_by_corpus[target_corpus].append({
                "id": f"official_{target_corpus}_{filename}_{ch['chunk_index']}",
                "document": ch["content"],
                "vector": vec,
                "metadata": ch_meta,
            })

        print(f"[ESG RAG] Indexed {len(chunks)} verbatim chunks from official PDF {filename} (sha256={actual_sha[:12]}...)")

    return records_by_corpus


def reembed_corpus(include_official: bool = True):
    """Ingest and re-embed all documents in the authoritative catalog and optional official PDF manifest."""
    persist_dir = get_chroma_persist_dir()
    os.makedirs(persist_dir, exist_ok=True)
    chroma = get_chroma_client()
    corpus_chunks: Dict[str, List[Dict[str, Any]]] = {c: [] for c in VALID_CORPORA}

    print(f"[ESG RAG] Starting corpus re-embedding with model: {EMBEDDING_MODEL}")

    for doc_entry in DOC_CATALOG:
        path = CORPUS_DIR / doc_entry["filename"]
        if not path.is_file():
            print(f"[ESG RAG] Warning: File not found: {path}")
            continue

        text = path.read_text(encoding="utf-8")
        target_corpus = doc_entry["corpus"]
        tenant_id = doc_entry["tenant_id"]
        doc_meta = dict(doc_entry["metadata"])
        doc_meta["tenant_id"] = tenant_id

        chunks = structure_aware_chunk(
            text=text,
            filename=doc_entry["filename"],
            doc_metadata=doc_meta,
            max_chunk_chars=900
        )

        for ch in chunks:
            ch_meta = {
                "embedding_space": embedding_space(),
                "filename": ch["filename"],
                "publisher": ch["publisher"],
                "year": ch["year"],
                "version": ch["version"],
                "scope": ch["scope"],
                "fuel": ch["fuel"],
                "gas": ch["gas"],
                "region": ch["region"],
                "language": ch["language"],
                "page": ch["page"],
                "section": ch["section"],
                "license": ch["license"],
                "tenant_id": tenant_id,
                "corpus": target_corpus,
                "verbatim": False,
                "is_official": False,
            }
            vec = compute_embedding(ch["content"])
            corpus_chunks[target_corpus].append({
                "id": f"{target_corpus}_{ch['filename']}_{ch['chunk_index']}",
                "document": ch["content"],
                "vector": vec,
                "metadata": ch_meta
            })

        print(f"[ESG RAG] Parsed {len(chunks)} structure-aware chunks from {doc_entry['filename']} (Corpus: {target_corpus})")

    if include_official:
        official_records = load_official_pdf_records()
        for c_name, recs in official_records.items():
            corpus_chunks[c_name].extend(recs)

    # Save to ChromaDB and JSON fallback store
    for c_name, records in corpus_chunks.items():
        if not records:
            continue

        # 1. Update fallback JSON store
        fallback_file = os.path.join(persist_dir, f"fallback_{c_name}.json")
        with open(fallback_file, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2, ensure_ascii=False)
        print(f"[ESG RAG] Wrote {len(records)} records to {fallback_file}")

        # 2. Update ChromaDB collection with collection metadata
        if chroma is not None:
            try:
                coll_name = f"esg_{c_name}"
                try:
                    chroma.delete_collection(name=coll_name)
                except Exception:
                    pass

                coll = chroma.create_collection(
                    name=coll_name,
                    metadata={
                        "embedding_model": EMBEDDING_MODEL,
                        "model_version": "v1.0",
                        "corpus_version": "2026.11",
                        "hnsw:space": "cosine"
                    }
                )
                coll.add(
                    ids=[r["id"] for r in records],
                    documents=[r["document"] for r in records],
                    embeddings=[r["vector"] for r in records],
                    metadatas=[r["metadata"] for r in records]
                )
                print(f"[ESG RAG] Updated Chroma collection '{coll_name}' with {len(records)} items.")
            except Exception as e:
                print(f"[ESG RAG] Chroma write error for {c_name}: {e}")

    # Reset BM25 cache
    reset_bm25_cache()
    print("[ESG RAG] Corpus re-embedding complete!")


if __name__ == "__main__":
    reembed_corpus()

