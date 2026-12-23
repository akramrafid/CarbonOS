import os
os.environ.setdefault("TRANSFORMERS_NO_TF", "1")
os.environ.setdefault("USE_TF", "0")
import hashlib
import importlib.util
import json
import re
import threading
from typing import List, Dict, Any, Optional, NamedTuple
from sqlalchemy.orm import Session
from .config import (
    CHROMA_PERSIST_DIR,
    get_chroma_persist_dir,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    EMBEDDING_MODEL,
    CORPUS_REGULATORY,
    CORPUS_EMISSION_FACTORS,
    CORPUS_TENANT_DOCS,
    VALID_CORPORA
)
from .models import ESGDocument, ESGChunk

# Vector store client singleton
_chroma_client = None
_chroma_client_dir = None
_embedding_model = None
_embedding_model_target = None
_embedding_model_lock = threading.Lock()  # one copy: it takes 1.6 GB, and requests run in several threads

def get_chroma_client():
    global _chroma_client, _chroma_client_dir
    disable_chroma = os.environ.get("ESG_DISABLE_CHROMA")
    if disable_chroma == "1" or (disable_chroma is None and os.environ.get("RENDER", "").lower() == "true"):
        return None
    persist_dir = get_chroma_persist_dir()
    if _chroma_client is None or _chroma_client_dir != persist_dir:
        try:
            import chromadb
            os.makedirs(persist_dir, exist_ok=True)
            _chroma_client = chromadb.PersistentClient(path=persist_dir)
            _chroma_client_dir = persist_dir
        except Exception as e:
            print(f"[ESG RAG] ChromaDB init error ({e}), using in-memory/file fallback")
            _chroma_client = False
            _chroma_client_dir = persist_dir
    return _chroma_client if _chroma_client is not False else None

def _embedding_model_off() -> bool:
    fast_env = os.environ.get("ESG_FAST_EMBEDDING")
    return fast_env == "1" or (fast_env is None and os.environ.get("RENDER", "").lower() == "true")


def get_embedding_model(model_name: Optional[str] = None):
    target = model_name or EMBEDDING_MODEL
    if _embedding_model_off():
        return None
    with _embedding_model_lock:
        return _load_embedding_model(target)


def _load_embedding_model(target: str):
    global _embedding_model, _embedding_model_target
    if _embedding_model is None or _embedding_model_target != target:
        _embedding_model_target = target
        try:
            from sentence_transformers import SentenceTransformer
            old_hf_offline = os.environ.get("HF_HUB_OFFLINE")
            try:
                os.environ["HF_HUB_OFFLINE"] = "1"
                m = SentenceTransformer(target, local_files_only=True)
            except Exception:
                if old_hf_offline is None:
                    os.environ.pop("HF_HUB_OFFLINE", None)
                else:
                    os.environ["HF_HUB_OFFLINE"] = old_hf_offline
                m = SentenceTransformer(target)
            else:
                if old_hf_offline is None:
                    os.environ.pop("HF_HUB_OFFLINE", None)
                else:
                    os.environ["HF_HUB_OFFLINE"] = old_hf_offline
            m._model_name = target
            _embedding_model = m
        except Exception as e:
            print(f"[ESG RAG] SentenceTransformer not loaded ({e}), using fast hash-vector fallback")
            _embedding_model = False
    return _embedding_model if _embedding_model is not False else None


def get_embedding_info(model_name: Optional[str] = None) -> Dict[str, Any]:
    target = model_name or EMBEDDING_MODEL
    model = get_embedding_model(target)
    if model is not None:
        dim = getattr(model, "get_sentence_embedding_dimension", lambda: 384)()
        return {
            "mode": "PRODUCTION",
            "model_name": target,
            "is_fallback": False,
            "dimension": dim
        }
    return {
        "mode": "FALLBACK EMBEDDING - NOT PRODUCTION",
        "model_name": "deterministic-hash-vector-384",
        "is_fallback": True,
        "dimension": 384
    }


def describe_embedding() -> Dict[str, Any]:
    """Which search model answers would use, without loading it: a status request must not cost 1.6 GB and seconds."""
    ready = bool(_embedding_model)
    if _embedding_model is None and importlib.util.find_spec("sentence_transformers"):
        from huggingface_hub import try_to_load_from_cache
        ready = isinstance(try_to_load_from_cache(EMBEDDING_MODEL, "config.json"), str)
    if ready and not _embedding_model_off():
        return {"model_name": EMBEDDING_MODEL, "is_fallback": False}
    return {"model_name": "deterministic-hash-vector-384", "is_fallback": True}


def embedding_space() -> str:
    return EMBEDDING_MODEL if get_embedding_model() is not None else "feature-hash-384-v1"


def compute_embedding(text: str, model_name: Optional[str] = None, is_query: bool = False) -> List[float]:
    """Generates 384-dimensional dense embedding vector."""
    target = model_name or EMBEDDING_MODEL
    model = get_embedding_model(target)
    if model is not None:
        try:
            payload = text
            if "e5" in target.lower() and not text.lstrip().startswith(("query:", "passage:")):
                payload = f"{'query' if is_query else 'passage'}: {text}"
            emb = model.encode(payload, normalize_embeddings=True, convert_to_numpy=True)
            return emb.tolist()
        except Exception as e:
            print(f"[ESG RAG] Error encoding with model: {e}")
            
    # Deterministic semantic hash fallback (384-dim normalized)
    import numpy as np
    words = re.findall(r'\w+', text.lower())
    vec = np.zeros(384, dtype=np.float32)
    for word in words:
        h = int(hashlib.md5(word.encode('utf-8')).hexdigest(), 16)
        idx = h % 384
        sign = 1.0 if ((h >> 9) & 1) else -1.0
        vec[idx] += sign
    norm = np.linalg.norm(vec)
    if norm > 1e-6:
        vec = vec / norm
    return vec.tolist()

MAX_INGEST_PAGES = int(os.getenv("ESG_MAX_INGEST_PAGES", "100"))
MAX_UNCOMPRESSED_ZIP_BYTES = 50 * 1024 * 1024


def _verify_zip_bounds(file_path: str) -> None:
    import zipfile
    with zipfile.ZipFile(file_path, "r") as zf:
        total_uncompressed = sum(info.file_size for info in zf.infolist())
        if total_uncompressed > MAX_UNCOMPRESSED_ZIP_BYTES:
            raise ValueError(f"Compressed office archive exceeds {MAX_UNCOMPRESSED_ZIP_BYTES} uncompressed bytes")


def extract_text_from_file(file_path: str, filename: str) -> List[Dict[str, Any]]:
    """
    Extracts text and page numbers from PDF, XLSX, CSV, TXT, or MD files.
    Returns list of {"page": int, "text": str}.
    """
    pages_data = []
    ext = os.path.splitext(filename)[1].lower()

    try:
        if ext == ".pdf":
            # Scanned PDFs yield no text: callers must report that, not parse raw bytes.
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                if len(pdf.pages) > MAX_INGEST_PAGES:
                    raise IngestRejected(f"PDF exceeds maximum page limit ({MAX_INGEST_PAGES})")
                for i, p in enumerate(pdf.pages):
                    txt = p.extract_text() or ""
                    if txt.strip():
                        pages_data.append({"page": i + 1, "text": txt})

        elif ext in [".xlsx", ".xls"]:
            if ext == ".xlsx":
                _verify_zip_bounds(file_path)
            import pandas as pd
            excel = pd.ExcelFile(file_path)
            for i, sheet_name in enumerate(excel.sheet_names):
                df = excel.parse(sheet_name)
                txt = f"Sheet: {sheet_name}\n" + df.to_string()
                pages_data.append({"page": i + 1, "text": txt})

        elif ext == ".csv":
            import pandas as pd
            df = pd.read_csv(file_path)
            pages_data.append({"page": 1, "text": df.to_string()})

        elif ext == ".docx":
            _verify_zip_bounds(file_path)
            import docx
            doc = docx.Document(file_path)
            full_text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
            pages_data.append({"page": 1, "text": full_text})
        else:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                pages_data.append({"page": 1, "text": f.read()})

    except Exception as e:
        # Never index the error text as if it were document content.
        print(f"[ESG RAG] Text extraction failed for {filename}: {type(e).__name__}")
        return []

    return [p for p in pages_data if p["text"].strip()]

def chunk_text(pages: List[Dict[str, Any]], chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[Dict[str, Any]]:
    """Splits document pages into overlapping semantic text chunks."""
    chunks = []
    chunk_idx = 0

    for item in pages:
        page_num = item["page"]
        text = item["text"]
        start = 0
        text_len = len(text)

        while start < text_len:
            end = min(start + chunk_size, text_len)
            # Try to break on sentence or newline if possible
            if end < text_len:
                last_newline = text.rfind('\n', start, end)
                last_period = text.rfind('. ', start, end)
                split_point = max(last_newline, last_period)
                if split_point > start + (chunk_size // 2):
                    end = split_point + 1

            chunk_str = text[start:end].strip()
            if chunk_str:
                chunks.append({
                    "chunk_index": chunk_idx,
                    "content": chunk_str,
                    "page_number": page_num,
                    "token_count": len(chunk_str.split())
                })
                chunk_idx += 1

            if end >= text_len:  # the page is complete; going back by the overlap would repeat its last lines
                break
            start = end - overlap if (end - overlap) > start else end

    return chunks

ALLOWED_EXTENSIONS = {".pdf", ".csv", ".xlsx", ".xls", ".txt", ".md", ".docx"}
MAX_UPLOAD_BYTES = int(os.getenv("ESG_MAX_UPLOAD_BYTES", str(20 * 1024 * 1024)))


class IngestRejected(ValueError):
    """Upload refused before anything is stored."""


class IngestResult(NamedTuple):
    document: ESGDocument
    pages: List[Dict[str, Any]]
    duplicate: bool


def safe_filename(filename: Optional[str]) -> str:
    """Display-safe basename. Never used to build a storage path."""
    base = re.split(r"[\\/]", filename or "")[-1]
    base = re.sub(r"[^A-Za-z0-9._ -]", "_", base).strip(" .")[:120]
    ext = os.path.splitext(base)[1].lower()
    if not base or ext not in ALLOWED_EXTENSIONS:
        raise IngestRejected(f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}")
    return base


def _storage_path(tenant_id: str, checksum: str, ext: str) -> str:
    """Server-generated path: uploads/<tenant>/<sha256><ext>, contained in the upload root."""
    root = os.path.realpath(os.path.join(get_chroma_persist_dir(), "uploads"))
    tenant_dir = re.sub(r"[^A-Za-z0-9_-]", "_", tenant_id)
    path = os.path.realpath(os.path.join(root, tenant_dir, checksum + ext))
    if not path.startswith(root + os.sep):
        raise IngestRejected("Invalid storage location")
    return path


def ingest_document(
    db: Session,
    file_bytes: bytes,
    filename: str,
    corpus: str = CORPUS_TENANT_DOCS,
    tenant_id: str = "default_tenant",
    meta_info: Optional[Dict[str, Any]] = None
) -> IngestResult:
    """
    Ingests document into the audit tables and vector store for one tenant.
    The caller is responsible for deriving tenant_id from an authenticated principal.
    Re-uploading identical bytes to the same tenant/corpus returns the existing document.
    """
    if corpus not in VALID_CORPORA:
        raise IngestRejected("Unknown corpus")
    filename = safe_filename(filename)
    if not file_bytes:
        raise IngestRejected("Empty file")
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise IngestRejected(f"File exceeds {MAX_UPLOAD_BYTES} bytes")

    ext = os.path.splitext(filename)[1].lower()
    checksum = hashlib.sha256(file_bytes).hexdigest()
    path = _storage_path(tenant_id, checksum, ext)

    existing = db.query(ESGDocument).filter(
        ESGDocument.tenant_id == tenant_id,
        ESGDocument.corpus == corpus,
        ESGDocument.checksum == checksum,
    ).first()
    if existing is not None and os.path.exists(path):
        return IngestResult(existing, extract_text_from_file(path, filename), True)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(file_bytes)

    pages = extract_text_from_file(path, filename)
    chunk_data = chunk_text(pages)
    # Before the first write: loading the model can take half a minute, and on SQLite everybody else's writes would wait.
    space, vectors = embedding_space(), [compute_embedding(c["content"]) for c in chunk_data]

    # Create document record
    doc_rec = ESGDocument(
        tenant_id=tenant_id,
        corpus=corpus,
        filename=filename,
        file_type=ext.replace('.', ''),
        file_size=len(file_bytes),
        checksum=checksum,
        chunk_count=len(chunk_data),
        meta_info=meta_info or {}
    )
    db.add(doc_rec)
    db.flush()

    # ChromaDB indexing
    chroma = get_chroma_client()
    collection = None
    if chroma is not None:
        try:
            collection = chroma.get_or_create_collection(
                name=f"esg_{corpus}",
                metadata={"hnsw:space": "cosine"}
            )
        except Exception as ce:
            print(f"[ESG RAG] Chroma collection fetch error: {ce}")

    # Fallback file storage for vectors
    fallback_store_file = os.path.join(get_chroma_persist_dir(), f"fallback_{corpus}.json")

    ids = []
    embeddings = []
    metadatas = []
    documents = []

    for c, vec in zip(chunk_data, vectors):
        chunk_rec = ESGChunk(
            document_id=doc_rec.id,
            chunk_index=c["chunk_index"],
            content=c["content"],
            token_count=c["token_count"],
            page_number=c["page_number"],
            vector_id=f"{doc_rec.id}_{c['chunk_index']}"
        )
        db.add(chunk_rec)

        chunk_id = f"{doc_rec.id}_{c['chunk_index']}"
        ids.append(chunk_id)
        embeddings.append(vec)
        documents.append(c["content"])
        meta_entry = {
            "embedding_space": space,
            "doc_id": doc_rec.id,
            "tenant_id": tenant_id,
            "filename": filename,
            "corpus": corpus,
            "page": c["page_number"]
        }
        if meta_info:
            for mk, mv in meta_info.items():
                if isinstance(mv, (str, int, float, bool)):
                    meta_entry[mk] = mv
        metadatas.append(meta_entry)

    if collection is not None and ids:
        try:
            collection.add(
                ids=ids,
                embeddings=embeddings,
                metadatas=metadatas,
                documents=documents
            )
        except Exception as e:
            print(f"[ESG RAG] Error saving to ChromaDB: {e}")

    # Always write to fallback store as secondary persistence
    try:
        existing = []
        if os.path.exists(fallback_store_file):
            with open(fallback_store_file, "r", encoding="utf-8") as f:
                existing = json.load(f)
        for i in range(len(ids)):
            existing.append({
                "id": ids[i],
                "vector": embeddings[i],
                "metadata": metadatas[i],
                "document": documents[i]
            })
        with open(fallback_store_file, "w", encoding="utf-8") as f:
            json.dump(existing, f)
    except Exception as fe:
        print(f"[ESG RAG] Fallback store error: {fe}")

    db.commit()
    db.refresh(doc_rec)
    return IngestResult(doc_rec, pages, False)


def ingest_official_pdf(
    db: Session,
    file_bytes: bytes,
    filename: str,
    publisher: str,
    year: int,
    corpus: str = CORPUS_REGULATORY,
    tenant_id: str = "global_regulatory",
    source_url: Optional[str] = None
) -> IngestResult:
    """Ingestion path for official PDFs with verifiable provenance.
    Preserves SHA256, verbatim status, and 1-based page indices so citations point at real pages."""
    if not filename.lower().endswith(".pdf"):
        raise IngestRejected("Official document must be a PDF file")
    checksum = hashlib.sha256(file_bytes).hexdigest()
    meta_info = {
        "publisher": publisher,
        "year": year,
        "source_url": source_url or "",
        "file_sha256": checksum,
        "verbatim": True,
        "is_official": True
    }
    return ingest_document(
        db=db,
        file_bytes=file_bytes,
        filename=filename,
        corpus=corpus,
        tenant_id=tenant_id,
        meta_info=meta_info
    )
