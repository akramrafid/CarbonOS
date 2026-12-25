"""
Versioned Corpus Registry and Idempotent Section-Aware Ingestion Pipeline (Phase 04B Gate C).

Key guarantees:
- Strict namespace separation: `official`, `tenant_private`, `demo`, `experimental`.
  Demo passages NEVER silently fill `official` or `tenant_private` namespaces.
- Fail-closed SHA-256 verification on official manifest PDFs (`corpus/official/manifest.json`).
- Deterministic section-aware & table-aware chunking with exact character offsets (`char_start`, `char_end`)
  against verbatim page text.
- Strict separation between `verbatim_text` (byte-faithful for citations) and `search_text`
  (Unicode NFC, Bangla->ASCII numerals, kerning-cleaned for bilingual lexical & dense search).
- Explicit failure recording on corrupt PDFs, empty/scanned PDFs, missing files, SHA-256 mismatches,
  and permission revocations — never invents text for unreadable inputs.
- Idempotent ingestion with duplicate-chunk deduplication, revision-change supersession, and
  permission removal without mutating git-tracked fixtures.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Literal, Optional, Sequence, Tuple

from .rag_contracts import (
    CorpusCoverageState,
    CorpusDocumentRecord,
    CorpusNamespace,
    OfficialReadinessStatus,
    VersionedChunk,
)

PARSER_VERSION = "carbonos.corpus_parser/04b.1"
OFFICIAL_CORPUS_DIR = Path(__file__).resolve().parent / "corpus" / "official"
OFFICIAL_MANIFEST_PATH = OFFICIAL_CORPUS_DIR / "manifest.json"
DEMO_CORPUS_DIR = Path(__file__).resolve().parent / "corpus"

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

# Common PDF ligature/kerning breaks observed in IPCC 2006 PDFs (applied ONLY to search_text, never verbatim_text)
_PDF_KERNING_FIXES: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bT\s+IER(S?)\b", re.IGNORECASE), r"TIER\1"),
    (re.compile(r"\bIntro\s+duction\b", re.IGNORECASE), "Introduction"),
    (re.compile(r"\bEmissi\s+on\b", re.IGNORECASE), "Emission"),
    (re.compile(r"\bcoll\s+ection\b", re.IGNORECASE), "collection"),
    (re.compile(r"\bun\s+certainty\b", re.IGNORECASE), "uncertainty"),
    (re.compile(r"\bti\s+me\b", re.IGNORECASE), "time"),
    (re.compile(r"\bA\s+VOIDING\b"), "AVOIDING"),
    (re.compile(r"\bT\s+REATMENT\b"), "TREATMENT"),
    (re.compile(r"\bS\s+ELECTING\b"), "SELECTING"),
    (re.compile(r"\bR\s+ELATION\b"), "RELATION"),
    (re.compile(r"\bD\s+ECISION\b"), "DECISION"),
    (re.compile(r"\bCO\s+2\b"), "CO2"),
    (re.compile(r"\bCH\s+4\b"), "CH4"),
    (re.compile(r"\bN\s+2\s*O\b"), "N2O"),
)

_IPCC_HEADING_RE = re.compile(
    r"^(?:(?:1|2)\.\d+(?:\.\d+){0,3}\s+[A-Za-z].*|TABLE\s+[12]\.\d+.*|Table\s+[12]\.\d+.*|"
    r"BOX\s+[12]\.\d+.*|Box\s+[12]\.\d+.*|EQUATION\s+[12]\.\d+.*|Equation\s+[12]\.\d+.*|Annex\s+\w+.*)$"
)
_IPCC_RUNNING_HEADER_RE = re.compile(
    r"^(?:Chapter\s+\d+:|Volume\s+\d+:|2006\s+IPCC\s+Guidelines|\d+\.\d+\s+2006\s+IPCC\s+Guidelines|"
    r"\d+\.\d+\s+IPCC\s+2006\s+Guidelines)",
    re.IGNORECASE,
)

DEMO_CORPUS_METADATA: Dict[str, Dict[str, object]] = {
    "ghg_protocol_standards.md": {
        "source_id": "demo_ghg_protocol_summary",
        "title": "GHG Protocol Corporate & Scope 2/3 Standards (Demo Summary)",
        "issuer": "CarbonOS Demo Fixture (Summarizing WRI/WBCSD)",
        "edition": "Demo Summary 2004/2015",
        "effective_date": "2015-01-01",
        "year": 2015,
        "language": "en",
        "jurisdiction": "GLOBAL",
        "license_ref": "DEMO_SUMMARY_ONLY (Not official verbatim WRI/WBCSD text)",
        "corpus": "regulatory",
        "tenant_id": "global_regulatory",
    },
    "bangladesh_climate_regulatory.md": {
        "source_id": "demo_bd_regulatory_summary",
        "title": "Bangladesh Climate Regulatory Framework (Demo Summary)",
        "issuer": "CarbonOS Demo Fixture (Summarizing MoEFCC/BERC)",
        "edition": "Demo Summary ECR 2023 / NDC 2021",
        "effective_date": "2023-03-05",
        "year": 2023,
        "language": "en",
        "jurisdiction": "BD-NATIONAL",
        "license_ref": "DEMO_SUMMARY_ONLY (Not official gazette text)",
        "corpus": "regulatory",
        "tenant_id": "global_regulatory",
    },
    "bd_grid_methodology.md": {
        "source_id": "demo_bd_grid_methodology",
        "title": "Bangladesh National Grid Emission Factor Methodology (Demo Summary)",
        "issuer": "CarbonOS Demo Methodology Note",
        "edition": "Provisional v2026-demo",
        "effective_date": "2026-01-01",
        "year": 2026,
        "language": "en",
        "jurisdiction": "BD-NATIONAL",
        "license_ref": "DEMO_SUMMARY_ONLY (Provisional, awaiting second approver & primary BPDB/Petrobangla sources)",
        "corpus": "emission_factors",
        "tenant_id": "global_ef",
    },
    "ipcc_2006_combustion_and_ar6_gwp.md": {
        "source_id": "demo_ipcc_combustion_ar6_summary",
        "title": "IPCC 2006 Combustion Factors & AR6 GWP Reference (Demo Summary)",
        "issuer": "CarbonOS Demo Fixture (Summarizing IPCC 2006 / AR6)",
        "edition": "Demo Summary IPCC 2006 / AR6 2021",
        "effective_date": "2021-08-09",
        "year": 2021,
        "language": "en",
        "jurisdiction": "GLOBAL",
        "license_ref": "DEMO_SUMMARY_ONLY (Not official verbatim IPCC text)",
        "corpus": "emission_factors",
        "tenant_id": "global_ef",
    },
    "dexterity_textiles_demo.md": {
        "source_id": "demo_dexterity_textiles_profile",
        "title": "Dexterity Textiles Ltd Sample Facility Profile (Demo Tenant Fixture)",
        "issuer": "CarbonOS Synthetic Demo Tenant",
        "edition": "Demo FY2025-26",
        "effective_date": "2025-07-01",
        "year": 2025,
        "language": "en",
        "jurisdiction": "BD-NATIONAL",
        "license_ref": "SYNTHETIC_DEMO_FIXTURE",
        "corpus": "tenant_docs",
        "tenant_id": "demo_tenant",
    },
}


class IngestionError(Exception):
    """Typed ingestion failure with explicit machine-readable reason code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def normalize_for_search(text: str) -> str:
    """
    Produce normalized search text WITHOUT mutating verbatim source text.
    - Unicode NFC normalization (critical for Bangla conjuncts/nukta consistency)
    - Bangla digits (০-৯) -> ASCII digits (0-9)
    - Kerning/chemical formula normalization (CO 2 -> CO2, T IER -> TIER)
    - Normalized thousands separators in numeric codes kept searchable alongside original
    """
    if not text:
        return ""
    norm = unicodedata.normalize("NFC", text)
    norm = norm.translate(_BN_DIGITS)
    norm = norm.replace("\u200c", "").replace("\u200d", "")
    for pat, repl in _PDF_KERNING_FIXES:
        norm = pat.sub(repl, norm)
    # Collapse excessive whitespace while preserving line structure
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in norm.splitlines()]
    joined = "\n".join(ln for ln in lines if ln)
    # Normalize IPCC-style space-grouped integers (e.g. "74 100" -> "74100") and comma-grouped
    # integers ("74,100" -> "74100") in search_text only so numeric queries match tables cleanly.
    joined = re.sub(r"(?<![\d.])(\d{1,3})[ ,](\d{3})(?!\d)", r"\1\2", joined)
    return joined


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def inspect_official_manifest(manifest_path: Optional[Path] = None) -> Tuple[List[Dict[str, object]], CorpusCoverageState]:
    """Audit `corpus/official/manifest.json` fail-closed against actual bytes on disk."""
    mpath = manifest_path or OFFICIAL_MANIFEST_PATH
    base_dir = mpath.parent
    if not mpath.is_file():
        coverage = CorpusCoverageState(
            active_namespaces=[],
            official_present_verified=0,
            official_expected=0,
            official_missing_filenames=[],
            is_official_complete=False,
            is_demo_only=True,
            official_readiness="NOT_EVALUABLE",
            coverage_notice="Official corpus manifest not found on disk.",
        )
        return [], coverage

    raw = json.loads(mpath.read_text(encoding="utf-8"))
    docs = raw.get("documents") or raw.get("sources") or []
    audited: List[Dict[str, object]] = []
    missing_files: List[str] = []
    verified_count = 0

    for item in docs:
        fname = str(item.get("filename") or "")
        fpath = base_dir / fname
        expected_sha = item.get("sha256")
        present = fpath.is_file()
        actual_sha = sha256_bytes(fpath.read_bytes()) if present else None
        sha_ok = bool(present and expected_sha and actual_sha and actual_sha.lower() == str(expected_sha).lower())
        if sha_ok:
            verified_count += 1
        else:
            missing_files.append(fname)
        audited.append({
            **item,
            "file_path": str(fpath),
            "file_present": present,
            "actual_sha256": actual_sha,
            "sha256_verified": sha_ok,
        })

    expected_count = len(docs)
    complete = (expected_count > 0) and (verified_count == expected_count)
    if complete:
        readiness: OfficialReadinessStatus = "EVALUATED_OFFICIAL"
        notice = f"All {verified_count}/{expected_count} official manifest PDFs are SHA-256 verified."
    elif verified_count > 0:
        readiness = "PARTIAL_OFFICIAL_IPCC_ONLY"
        notice = (
            f"Partial official corpus: {verified_count}/{expected_count} PDFs SHA-256 verified "
            f"(IPCC 2006 Vol. 2 Ch. 1–2 only). Missing {len(missing_files)} primary standards: "
            f"{', '.join(missing_files)}. Full official regulatory RAG remains NOT_EVALUABLE."
        )
    else:
        readiness = "NOT_EVALUABLE"
        notice = "Zero official manifest PDFs are SHA-256 verified on disk; official corpus is NOT_EVALUABLE."

    coverage = CorpusCoverageState(
        active_namespaces=["official"] if verified_count > 0 else [],
        official_present_verified=verified_count,
        official_expected=expected_count,
        official_missing_filenames=missing_files,
        is_official_complete=complete,
        is_demo_only=(verified_count == 0),
        official_readiness=readiness,
        coverage_notice=notice,
    )
    return audited, coverage


def extract_pdf_pages_strict(pdf_path: Path, expected_sha256: Optional[str] = None) -> Tuple[str, List[Tuple[int, str]]]:
    """
    Extract per-page verbatim text from a PDF with fail-closed integrity and readability checks.
    Raises `IngestionError` for missing files, SHA-256 mismatches, corrupt PDFs, or scanned/empty PDFs.
    """
    if not pdf_path.is_file():
        raise IngestionError("MISSING_FILE", f"Source file does not exist: {pdf_path.name}")

    raw_bytes = pdf_path.read_bytes()
    actual_sha = sha256_bytes(raw_bytes)
    if expected_sha256 and actual_sha.lower() != expected_sha256.lower():
        raise IngestionError(
            "SHA256_MISMATCH",
            f"SHA-256 mismatch for {pdf_path.name}: expected {expected_sha256[:12]}..., got {actual_sha[:12]}...",
        )

    import io

    pages: List[Tuple[int, str]] = []
    non_empty_chars = 0

    try:
        from pypdf import PdfReader
    except ImportError:
        PdfReader = None  # type: ignore[assignment]

    if PdfReader is not None:
        try:
            reader = PdfReader(io.BytesIO(raw_bytes))
            if len(reader.pages) == 0:
                raise IngestionError("EMPTY_PDF", f"PDF {pdf_path.name} has zero pages")
        except IngestionError:
            raise
        except Exception as exc:
            raise IngestionError("CORRUPT_PDF", f"Failed to parse PDF {pdf_path.name}: {type(exc).__name__}") from exc

        for idx, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text() or ""
            except Exception as exc:
                raise IngestionError("CORRUPT_PDF", f"Failed reading page {idx} of {pdf_path.name}: {type(exc).__name__}") from exc
            non_empty_chars += len(text.strip())
            pages.append((idx, text))
    else:
        try:
            import pdfplumber
            with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
                if len(pdf.pages) == 0:
                    raise IngestionError("EMPTY_PDF", f"PDF {pdf_path.name} has zero pages")
                for idx, page in enumerate(pdf.pages, start=1):
                    try:
                        text = page.extract_text() or ""
                    except Exception as exc:
                        raise IngestionError("CORRUPT_PDF", f"Failed reading page {idx} of {pdf_path.name}: {type(exc).__name__}") from exc
                    non_empty_chars += len(text.strip())
                    pages.append((idx, text))
        except IngestionError:
            raise
        except Exception as exc:
            raise IngestionError("CORRUPT_PDF", f"Failed to parse PDF {pdf_path.name}: {type(exc).__name__}") from exc

    if non_empty_chars < 40:
        raise IngestionError(
            "SCANNED_OR_EMPTY_PDF",
            f"PDF {pdf_path.name} yielded only {non_empty_chars} extractable characters (likely scanned image; refusing to invent text).",
        )
    return actual_sha, pages


def _looks_like_table_block(text: str) -> bool:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return False
    pipe_lines = sum(1 for ln in lines if ln.count("|") >= 2)
    if pipe_lines >= 2:
        return True
    first = lines[0].strip()
    if re.match(r"^TABLE\s+[12]\.\d+", first, re.IGNORECASE):
        return True
    numeric_dense = sum(1 for ln in lines if len(re.findall(r"\d+(?:[.,]\d+)?", ln)) >= 3)
    return numeric_dense >= 4 and len(lines) >= 5


def _is_toc_or_running_header_only(text: str) -> bool:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return True
    dot_leader_lines = sum(1 for ln in lines if "...." in ln or "……" in ln)
    if dot_leader_lines >= 3:
        return True
    non_header_lines = [ln for ln in lines if not _IPCC_RUNNING_HEADER_RE.match(ln)]
    if not non_header_lines:
        return True
    # Pure frontmatter comment block in demo markdown (`<!-- ... -->`)
    joined = " ".join(non_header_lines)
    if joined.startswith("<!--") and joined.endswith("-->"):
        return True
    return False
def _detect_heading(line: str) -> Optional[str]:
    stripped = line.strip()
    if not stripped or len(stripped) > 140:
        return None
    if _IPCC_RUNNING_HEADER_RE.match(stripped):
        return None
    if "...." in stripped or "……" in stripped:
        # Table of contents dot-leader entry — not a body heading
        return None
    if _IPCC_HEADING_RE.match(stripped):
        return normalize_for_search(stripped)[:200]
    return None


def chunk_markdown_document(
    *,
    raw_text: str,
    source_id: str,
    document_id: str,
    filename: str,
    namespace: CorpusNamespace,
    corpus: Literal["regulatory", "emission_factors", "tenant_docs"],
    tenant_id: str,
    file_sha256: str,
    edition: str,
    effective_date: Optional[str],
    jurisdiction: str,
    license_ref: str,
    max_chars: int = 1100,
    overlap_chars: int = 140,
    supersession_id: Optional[str] = None,
) -> List[VersionedChunk]:
    """Deterministic section-aware & table-preserving chunker for Markdown/text documents."""
    if not raw_text.strip():
        return []

    heading_pattern = re.compile(r"^(#{1,4})\s+(.+)$", re.MULTILINE)
    matches = list(heading_pattern.finditer(raw_text))

    sections: List[Tuple[str, int, int]] = []
    if not matches:
        sections.append(("General", 0, len(raw_text)))
    else:
        has_subheadings = any(len(m.group(1)) >= 2 for m in matches)
        doc_title = ""
        for idx, m in enumerate(matches):
            level = len(m.group(1))
            title = m.group(2).strip()[:200]
            start = m.start()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw_text)
            if level == 1 and has_subheadings:
                # Preserve H1 title as document context rather than indexing a competing metadata-only stub chunk
                doc_title = title
                body_lines = [
                    ln.strip() for ln in raw_text[m.end():end].splitlines()
                    if ln.strip() and not ln.strip().startswith("**") and not ln.strip().startswith(">")
                ]
                if len(" ".join(body_lines)) < 120:
                    continue
            heading_label = title if not doc_title or level == 1 else f"{title}"
            sections.append((heading_label, start, end))

    chunks: List[VersionedChunk] = []
    seen_hashes: set[str] = set()
    seq = 0

    for heading, sec_start, sec_end in sections:
        sec_text = raw_text[sec_start:sec_end]
        if not sec_text.strip():
            continue

        is_table = _looks_like_table_block(sec_text)
        # Keep tables whole up to 1800 chars so row/column alignment stays intact
        effective_max = max(max_chars, 1800) if is_table else max_chars
        if len(sec_text) <= effective_max:
            sub_spans = [(sec_start, sec_end)]
        else:
            sub_spans = []
            cursor = 0
            while cursor < len(sec_text):
                end_rel = min(len(sec_text), cursor + effective_max)
                if end_rel < len(sec_text):
                    # Break on paragraph or line boundary when possible
                    nl = sec_text.rfind("\n\n", cursor + 200, end_rel)
                    if nl == -1:
                        nl = sec_text.rfind("\n", cursor + 200, end_rel)
                    if nl != -1 and nl > cursor:
                        end_rel = nl
                sub_spans.append((sec_start + cursor, sec_start + end_rel))
                if end_rel >= len(sec_text):
                    break
                cursor = max(end_rel - overlap_chars, cursor + 1)

        for c_start, c_end in sub_spans:
            verbatim = raw_text[c_start:c_end].strip()
            if len(verbatim) < 20 or _is_toc_or_running_header_only(verbatim):
                continue
            c_sha = sha256_text(verbatim)
            if c_sha in seen_hashes:
                continue
            seen_hashes.add(c_sha)
            search = normalize_for_search(f"{heading}\n{verbatim}")
            chunk_id = f"{source_id}::p1::c{seq:04d}::{c_sha[:10]}"
            seq += 1
            chunks.append(
                VersionedChunk(
                    chunk_id=chunk_id,
                    source_id=source_id,
                    document_id=document_id,
                    filename=filename,
                    namespace=namespace,
                    corpus=corpus,
                    tenant_id=tenant_id,
                    page_number=1,
                    section_heading=heading,
                    char_start=c_start,
                    char_end=c_end,
                    verbatim_text=verbatim,
                    search_text=search,
                    chunk_sha256=c_sha,
                    file_sha256=file_sha256,
                    edition=edition,
                    effective_date=effective_date,
                    jurisdiction=jurisdiction,
                    license_ref=license_ref,
                    parser_version=PARSER_VERSION,
                    is_table=_looks_like_table_block(verbatim),
                    supersession_id=supersession_id,
                )
            )
    return chunks


def chunk_pdf_pages(
    *,
    pages: Sequence[Tuple[int, str]],
    source_id: str,
    document_id: str,
    filename: str,
    namespace: CorpusNamespace,
    corpus: Literal["regulatory", "emission_factors", "tenant_docs"],
    tenant_id: str,
    file_sha256: str,
    edition: str,
    effective_date: Optional[str],
    jurisdiction: str,
    license_ref: str,
    max_chars: int = 1250,
    overlap_chars: int = 160,
    supersession_id: Optional[str] = None,
) -> Tuple[List[VersionedChunk], int]:
    """
    Deterministic section-aware & table-aware PDF chunker.
    Preserves exact per-page character offsets (`char_start`, `char_end`), tracks active section headings
    across page boundaries, deduplicates repeated pages/chunks by content SHA-256, and returns
    `(chunks, deduplicated_count)`.
    """
    chunks: List[VersionedChunk] = []
    seen_page_hashes: set[str] = set()
    seen_chunk_hashes: set[str] = set()
    deduplicated = 0
    active_section = "Front Matter"
    seq = 0

    for page_num, page_text in pages:
        stripped_page = page_text.strip()
        if len(stripped_page) < 25 or _is_toc_or_running_header_only(stripped_page):
            continue
        p_hash = sha256_text(normalize_for_search(stripped_page))
        if p_hash in seen_page_hashes:
            deduplicated += 1
            continue
        seen_page_hashes.add(p_hash)

        # Split page into heading-bounded spans with exact offsets into `page_text`
        lines = page_text.splitlines(keepends=True)
        spans: List[Tuple[str, int, int]] = []
        cur_start = 0
        offset = 0
        for ln in lines:
            detected = _detect_heading(ln)
            if detected:
                if offset > cur_start and page_text[cur_start:offset].strip():
                    spans.append((active_section, cur_start, offset))
                active_section = detected
                cur_start = offset
            offset += len(ln)
        if offset > cur_start and page_text[cur_start:offset].strip():
            spans.append((active_section, cur_start, offset))

        for heading, s_start, s_end in spans:
            block = page_text[s_start:s_end]
            if len(block.strip()) < 25:
                continue
            is_table = _looks_like_table_block(block)
            eff_max = 1750 if is_table else max_chars
            # Extract table header lines so split continuation tables preserve column context in search_text
            block_lines = [ln for ln in block.splitlines() if ln.strip()]
            table_header = " | ".join(block_lines[:3])[:240] if is_table else ""

            if len(block) <= eff_max:
                sub_ranges = [(s_start, s_end)]
            else:
                sub_ranges = []
                cursor = 0
                while cursor < len(block):
                    end_rel = min(len(block), cursor + eff_max)
                    if end_rel < len(block):
                        nl = block.rfind("\n", cursor + 240, end_rel)
                        if nl != -1 and nl > cursor:
                            end_rel = nl
                    sub_ranges.append((s_start + cursor, s_start + end_rel))
                    if end_rel >= len(block):
                        break
                    cursor = max(end_rel - overlap_chars, cursor + 1)

            for c_start, c_end in sub_ranges:
                verbatim = page_text[c_start:c_end].strip()
                if len(verbatim) < 25 or _is_toc_or_running_header_only(verbatim):
                    continue
                c_sha = sha256_text(verbatim)
                if c_sha in seen_chunk_hashes:
                    deduplicated += 1
                    continue
                seen_chunk_hashes.add(c_sha)
                prefix = f"{heading}\n{table_header}\n" if (is_table and table_header) else f"{heading}\n"
                search = normalize_for_search(prefix + verbatim)
                chunk_id = f"{source_id}::p{page_num:03d}::c{seq:04d}::{c_sha[:10]}"
                seq += 1
                chunks.append(
                    VersionedChunk(
                        chunk_id=chunk_id,
                        source_id=source_id,
                        document_id=document_id,
                        filename=filename,
                        namespace=namespace,
                        corpus=corpus,
                        tenant_id=tenant_id,
                        page_number=page_num,
                        section_heading=heading,
                        char_start=c_start,
                        char_end=c_end,
                        verbatim_text=verbatim,
                        search_text=search,
                        chunk_sha256=c_sha,
                        file_sha256=file_sha256,
                        edition=edition,
                        effective_date=effective_date,
                        jurisdiction=jurisdiction,
                        license_ref=license_ref,
                        parser_version=PARSER_VERSION,
                        is_table=is_table or _looks_like_table_block(verbatim),
                        supersession_id=supersession_id,
                    )
                )

    return chunks, deduplicated


@dataclass
class IngestionResult:
    document: CorpusDocumentRecord
    chunks: List[VersionedChunk]
    was_duplicate: bool
    superseded_previous_version: bool
    deduplicated_chunks: int


class VersionedCorpusRegistry:
    """
    In-memory / JSON-serializable versioned corpus registry with strict namespace isolation,
    idempotent re-ingestion, revision supersession, and permission revocation.
    """

    def __init__(self) -> None:
        self.documents: Dict[str, CorpusDocumentRecord] = {}
        self.chunks_by_source: Dict[str, List[VersionedChunk]] = {}
        self.superseded_history: Dict[str, List[CorpusDocumentRecord]] = {}
        self.failures: List[Dict[str, str]] = []

    def ingest_markdown(
        self,
        *,
        raw_text: str,
        source_id: str,
        title: str,
        filename: str,
        issuer: str,
        edition: str,
        effective_date: Optional[str],
        year: Optional[int],
        jurisdiction: str,
        license_ref: str,
        namespace: CorpusNamespace,
        corpus: Literal["regulatory", "emission_factors", "tenant_docs"],
        tenant_id: str,
        language: Literal["en", "bn", "bilingual"] = "en",
        canonical_url: Optional[str] = None,
    ) -> IngestionResult:
        file_sha = sha256_bytes(raw_text.encode("utf-8"))
        existing = self.documents.get(source_id)
        if existing and existing.ingestion_status == "INDEXED" and existing.file_sha256 == file_sha:
            return IngestionResult(
                document=existing,
                chunks=list(self.chunks_by_source.get(source_id, [])),
                was_duplicate=True,
                superseded_previous_version=False,
                deduplicated_chunks=0,
            )

        superseded_prev = False
        supersession_id = None
        if existing and existing.file_sha256 != file_sha:
            superseded_prev = True
            supersession_id = existing.file_sha256[:16]
            old_rec = existing.model_copy(update={"ingestion_status": "SUPERSEDED"})
            self.superseded_history.setdefault(source_id, []).append(old_rec)

        chunks = chunk_markdown_document(
            raw_text=raw_text,
            source_id=source_id,
            document_id=source_id,
            filename=filename,
            namespace=namespace,
            corpus=corpus,
            tenant_id=tenant_id,
            file_sha256=file_sha,
            edition=edition,
            effective_date=effective_date,
            jurisdiction=jurisdiction,
            license_ref=license_ref,
            supersession_id=supersession_id,
        )
        doc = CorpusDocumentRecord(
            source_id=source_id,
            title=title,
            filename=filename,
            issuer=issuer,
            edition=edition,
            effective_date=effective_date,
            year=year,
            language=language,
            jurisdiction=jurisdiction,
            license_ref=license_ref,
            file_sha256=file_sha,
            canonical_url=canonical_url,
            extraction_method="markdown_section_aware",
            parser_version=PARSER_VERSION,
            namespace=namespace,
            corpus=corpus,
            tenant_id=tenant_id,
            ingestion_status="INDEXED",
            page_count=1,
            chunk_count=len(chunks),
            supersession_id=supersession_id,
        )
        self.documents[source_id] = doc
        self.chunks_by_source[source_id] = chunks
        return IngestionResult(
            document=doc,
            chunks=chunks,
            was_duplicate=False,
            superseded_previous_version=superseded_prev,
            deduplicated_chunks=0,
        )

    def ingest_pdf(
        self,
        *,
        pdf_path: Path,
        source_id: str,
        title: str,
        issuer: str,
        edition: str,
        effective_date: Optional[str],
        year: Optional[int],
        jurisdiction: str,
        license_ref: str,
        namespace: CorpusNamespace,
        corpus: Literal["regulatory", "emission_factors", "tenant_docs"],
        tenant_id: str,
        expected_sha256: Optional[str] = None,
        canonical_url: Optional[str] = None,
    ) -> IngestionResult:
        try:
            actual_sha, pages = extract_pdf_pages_strict(pdf_path, expected_sha256=expected_sha256)
        except IngestionError as exc:
            self.failures.append({
                "source_id": source_id,
                "filename": pdf_path.name,
                "code": exc.code,
                "message": exc.message,
            })
            raise

        existing = self.documents.get(source_id)
        if existing and existing.ingestion_status == "INDEXED" and existing.file_sha256 == actual_sha:
            return IngestionResult(
                document=existing,
                chunks=list(self.chunks_by_source.get(source_id, [])),
                was_duplicate=True,
                superseded_previous_version=False,
                deduplicated_chunks=0,
            )

        superseded_prev = False
        supersession_id = None
        if existing and existing.file_sha256 != actual_sha:
            superseded_prev = True
            supersession_id = existing.file_sha256[:16]
            old_rec = existing.model_copy(update={"ingestion_status": "SUPERSEDED"})
            self.superseded_history.setdefault(source_id, []).append(old_rec)

        chunks, dedup = chunk_pdf_pages(
            pages=pages,
            source_id=source_id,
            document_id=source_id,
            filename=pdf_path.name,
            namespace=namespace,
            corpus=corpus,
            tenant_id=tenant_id,
            file_sha256=actual_sha,
            edition=edition,
            effective_date=effective_date,
            jurisdiction=jurisdiction,
            license_ref=license_ref,
            supersession_id=supersession_id,
        )
        doc = CorpusDocumentRecord(
            source_id=source_id,
            title=title,
            filename=pdf_path.name,
            issuer=issuer,
            edition=edition,
            effective_date=effective_date,
            year=year,
            language="en",
            jurisdiction=jurisdiction,
            license_ref=license_ref,
            file_sha256=actual_sha,
            canonical_url=canonical_url,
            extraction_method="pypdf_section_table_aware",
            parser_version=PARSER_VERSION,
            namespace=namespace,
            corpus=corpus,
            tenant_id=tenant_id,
            ingestion_status="INDEXED",
            page_count=len(pages),
            chunk_count=len(chunks),
            supersession_id=supersession_id,
        )
        self.documents[source_id] = doc
        self.chunks_by_source[source_id] = chunks
        return IngestionResult(
            document=doc,
            chunks=chunks,
            was_duplicate=False,
            superseded_previous_version=superseded_prev,
            deduplicated_chunks=dedup,
        )

    def revoke_source(self, source_id: str, reason: str = "permission_revoked") -> bool:
        """Immediately remove active chunks for a source when permission/license is withdrawn."""
        doc = self.documents.get(source_id)
        if not doc:
            return False
        self.documents[source_id] = doc.model_copy(update={"ingestion_status": "REVOKED"})
        self.chunks_by_source.pop(source_id, None)
        self.failures.append({"source_id": source_id, "filename": doc.filename, "code": "REVOKED", "message": reason})
        return True

    def active_chunks(
        self,
        *,
        namespaces: Optional[Iterable[CorpusNamespace]] = None,
        tenant_id: Optional[str] = None,
        corpus: Optional[str] = None,
    ) -> List[VersionedChunk]:
        """Return strictly authorized, non-revoked, non-superseded chunks."""
        ns_set = set(namespaces) if namespaces is not None else None
        out: List[VersionedChunk] = []
        for sid, doc in self.documents.items():
            if doc.ingestion_status != "INDEXED":
                continue
            if ns_set is not None and doc.namespace not in ns_set:
                continue
            if corpus and corpus != "all" and doc.corpus != corpus:
                continue
            if doc.namespace == "tenant_private" and tenant_id and doc.tenant_id != tenant_id:
                continue
            out.extend(self.chunks_by_source.get(sid, []))
        return out

    def manifest_fingerprint(self) -> str:
        """Deterministic SHA-256 fingerprint of active indexed sources + chunk hashes."""
        payload = {
            "parser_version": PARSER_VERSION,
            "sources": [
                {
                    "source_id": sid,
                    "namespace": doc.namespace,
                    "file_sha256": doc.file_sha256,
                    "chunk_hashes": [c.chunk_sha256 for c in self.chunks_by_source.get(sid, [])],
                }
                for sid, doc in sorted(self.documents.items())
                if doc.ingestion_status == "INDEXED"
            ],
        }
        return sha256_text(json.dumps(payload, sort_keys=True))


def build_default_registry(
    *,
    include_official: bool = True,
    include_demo: bool = True,
    official_manifest_path: Optional[Path] = None,
    demo_dir: Optional[Path] = None,
) -> Tuple[VersionedCorpusRegistry, CorpusCoverageState]:
    """
    Build a deterministic versioned registry from the pinned official PDFs (namespace='official')
    and isolated demo fixtures (namespace='demo'). Never conflates demo with official.
    """
    reg = VersionedCorpusRegistry()
    audited, coverage = inspect_official_manifest(official_manifest_path)

    if include_official:
        from .corpus_governance import load, may_cite
        governed = load()
        for entry in audited:
            fname = str(entry["filename"])
            if not entry.get("sha256_verified") or not may_cite(fname, str(entry["sha256"]), governed):
                continue
            sid = Path(fname).stem.lower()
            reg.ingest_pdf(
                pdf_path=Path(str(entry["file_path"])),
                source_id=f"official_{sid}",
                title=str(entry.get("version") or fname),
                issuer=str(entry.get("publisher") or "Official Publisher"),
                edition=str(entry.get("version") or "Unknown Edition"),
                effective_date=f"{entry.get('year')}-01-01" if entry.get("year") else None,
                year=int(entry["year"]) if entry.get("year") else None,
                jurisdiction=str(entry.get("region") or "GLOBAL"),
                license_ref=str(entry.get("license") or "Official Public"),
                namespace="official",
                corpus=str(entry.get("corpus") or "emission_factors"),  # type: ignore[arg-type]
                tenant_id=str(entry.get("tenant_id") or "global_ef"),
                expected_sha256=str(entry["sha256"]),
                canonical_url=str(entry.get("source_url")) if entry.get("source_url") else None,
            )

    if include_demo:
        ddir = demo_dir or DEMO_CORPUS_DIR
        for fname, meta in DEMO_CORPUS_METADATA.items():
            fpath = ddir / fname
            if not fpath.is_file():
                continue
            reg.ingest_markdown(
                raw_text=fpath.read_text(encoding="utf-8"),
                source_id=str(meta["source_id"]),
                title=str(meta["title"]),
                filename=fname,
                issuer=str(meta["issuer"]),
                edition=str(meta["edition"]),
                effective_date=str(meta["effective_date"]),
                year=int(meta["year"]),  # type: ignore[arg-type]
                jurisdiction=str(meta["jurisdiction"]),
                license_ref=str(meta["license_ref"]),
                namespace="demo",
                corpus=str(meta["corpus"]),  # type: ignore[arg-type]
                tenant_id=str(meta["tenant_id"]),
            )

    return reg, coverage
