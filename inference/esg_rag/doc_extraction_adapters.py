"""
Bounded document intelligence adapters for CarbonOS Phase 04A.

Implements three deterministic, strictly offline/local CPU configurations behind a single typed contract:
1. `baseline_profile_v1`         — exact unmodified `bill_extract.extract()` wrapped in DocumentExtractionResult.
2. `candidate_a_token_norm_v1`   — targeted EN/BN attached-unit splitting, Bangla unit/currency normalization,
                                   inline `key:value` / `key=value` splitting, and expanded EN/BN date formats.
3. `candidate_b_layout_guarded_v1` — Candidate A + adaptive skew-tolerant row clustering, cross-column anchor
                                   stop boundaries (eliminating missing-value hallucinations), strict dimensional
                                   unit validation (`state="invalid"` on mismatch), multi-occurrence conflict
                                   detection (`state="ambiguous"`), OCR low-confidence abstention (`state="abstained"`),
                                   and safe bilingual fallback proposals when `profile_def` is absent.

Security & scientific invariants:
- Strictly review-only: every field emits `human_verification_status="unverified"` and `human_review_required=True`.
- Never writes to the ledger, never approves/verifies values, never executes model text, never logs document text.
- Cache keys are strictly tenant-scoped `(organization_id, bill_id, document_sha256, profile_sig, method)`.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import logging
import re
import threading
import time
import unicodedata
from collections import OrderedDict
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from . import bill_extract as bx
from . import bill_profiles as bp
from .bill_text import BillParseError, MONTHS, normalise_token, parse_date, parse_number, to_ascii_digits
from .doc_extraction_contract import (
    CoordinateSpace,
    DocumentExtractionResult,
    DocumentIntelligenceStatus,
    EngineCapabilityState,
    ExtractedFieldProposal,
)
from .ocr_fallback import is_vision_llm_enabled


def _safe_check_tesseract() -> Tuple[bool, str, List[str]]:
    """Lazy-load optional local OCR check so lightweight ESG runtimes without cv2/pytesseract start cleanly."""
    try:
        from .ocr import check_tesseract_environment
        return check_tesseract_environment()
    except ImportError as exc:
        return False, f"Local OCR optional dependency not installed ({exc})", []

log = logging.getLogger("esg.doc_intel")

# Default promoted after Gate E validation (`--split val`, 7/7 pre-registered promotion rules passed);
# frozen prior to held-out `--split test` execution.
DEFAULT_METHOD = "candidate_b_layout_guarded_v1"

# Per-field OCR confidence thresholds matching bill_service.FIELD_CONFIDENCE_THRESHOLDS
_OCR_THRESHOLDS: Dict[str, float] = {
    "energy.kwh.total": 0.85,
    "gas.volume.total": 0.85,
    "gas.volume.corrected": 0.85,
    "cost.total": 0.85,
    "account.number": 0.80,
    "meter.serial": 0.80,
    "period.start": 0.80,
    "period.end": 0.80,
}
_DEFAULT_OCR_THRESHOLD = 0.75

# Canonical unit alias map (EN + BN + currency symbols) across dimensions so mismatches are caught cleanly
_UNIT_ALIAS_TO_CANONICAL: Dict[str, str] = {
    "kwh": "kWh",
    "mwh": "MWh",
    "gj": "GJ",
    "mj": "MJ",
    "kw": "kW",
    "mw": "MW",
    "kva": "kVA",
    "kvar": "kvar",
    "kvarh": "kvarh",
    "m3": "m3",
    "sm3": "Sm3",
    "nm3": "Nm3",
    "cft": "cft",
    "ft3": "ft3",
    "l": "L",
    "ltr": "L",
    "liter": "L",
    "litre": "L",
    "liters": "L",
    "litres": "L",
    "kg": "kg",
    "bdt": "BDT",
    "tk": "BDT",
    "taka": "BDT",
    "৳": "BDT",
    "টাকা": "BDT",
    "কি.ও.ঘ": "kWh",
    "কি.ও.ঘ.": "kWh",
    "কিওঘ": "kWh",
    "ইউনিট": "kWh",
    "কি.ও": "kW",
    "কি.ও.": "kW",
    "ঘনমিটার": "m3",
    "লিটার": "L",
    "কেজি": "kg",
    "%": "%",
}

# Longer suffixes matched first when splitting attached numeric+unit tokens (e.g. "14400kWh", "১২,৫০০কি.ও.ঘ.")
_ATTACHED_UNIT_PATTERNS = sorted(_UNIT_ALIAS_TO_CANONICAL.keys(), key=len, reverse=True)
_ATTACHED_UNIT_REGEX = re.compile(
    r"^(?P<prefix>[৳]?)(?P<num>-?[0-9০-৯][0-9০-৯,]*(?:\.[0-9০-৯]+)?)(?:/-)?(?P<suffix>"
    + "|".join(re.escape(u) for u in _ATTACHED_UNIT_PATTERNS)
    + r")?(?:/-)?$",
    re.IGNORECASE,
)

# Tenant-scoped bounded in-memory suggestion cache (max 256 entries, thread-safe)
_CACHE_LOCK = threading.Lock()
_CACHE_MAX = 256
_SUGGESTION_CACHE: "OrderedDict[Tuple[str, str, str, str, str], DocumentExtractionResult]" = OrderedDict()

_EMPTY_PROFILE = {
    "parameters": {},
    "groups": {"bill": None},
    "fields": [],
    "tables": [],
    "sections": {},
    "rules": [],
    "derived": [],
}

_FALLBACK_PROFILE_CACHE: Optional[dict] = None


def clear_suggestion_cache() -> None:
    with _CACHE_LOCK:
        _SUGGESTION_CACHE.clear()


def _coord_space_for(source: str) -> CoordinateSpace:
    if source == "ocr":
        return "image_pixels_300dpi"
    if source == "manual":
        return "layout_points"
    return "pdf_points"


def _format_value(v: object) -> Optional[str]:
    if v is None:
        return None
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, Decimal):
        val = v
        if val == val.to_integral_value():
            return format(val.to_integral_value(), "f")
        if val.as_tuple().exponent < -10:
            with localcontext() as ctx:
                ctx.prec = 80
                val = val.quantize(Decimal("0.0000000001"))
        s = format(val, "f").rstrip("0").rstrip(".")
        return s or "0"
    if isinstance(v, dt.date):
        return v.isoformat()
    return str(v)[:500]


def _normalize_unit_token(raw_tok: str) -> Optional[str]:
    cleaned = unicodedata.normalize("NFC", raw_tok).strip()
    if cleaned in _UNIT_ALIAS_TO_CANONICAL:
        return _UNIT_ALIAS_TO_CANONICAL[cleaned]
    stripped = cleaned.strip(" ,;()/-–—").rstrip(".")
    for cand in (cleaned, cleaned.casefold(), stripped, stripped.casefold(), stripped + "."):
        if cand in _UNIT_ALIAS_TO_CANONICAL:
            return _UNIT_ALIAS_TO_CANONICAL[cand]
    return None


def parse_date_extended(text: str) -> dt.date:
    """Extended EN/BN date parser supporting ISO, dd-mm-yyyy, dd Mon yyyy, dd-Mon-yyyy, Mon dd, yyyy."""
    try:
        return parse_date(text)
    except BillParseError:
        pass
    s = to_ascii_digits(text).strip().strip(",;")
    # dd-Mon-yyyy or dd/Mon/yyyy (EN or BN month name, e.g. 01-May-2026 or ০১-মে-২০২৬)
    m = re.fullmatch(r"(\d{1,2})[-/.]([^\d\s,/-]+)[-/.](\d{4})", s)
    if m:
        mon = MONTHS.get(unicodedata.normalize("NFC", m.group(2)).casefold())
        if mon:
            try:
                return dt.date(int(m.group(3)), mon, int(m.group(1)))
            except ValueError as e:
                raise BillParseError(f"Not a calendar date: {text!r}") from e
    # Mon dd, yyyy or Mon dd yyyy (e.g. May 1, 2026)
    m = re.fullmatch(r"([^\d\s,]+)\s+(\d{1,2}),?\s+(\d{4})", s)
    if m:
        mon = MONTHS.get(unicodedata.normalize("NFC", m.group(1)).casefold())
        if mon:
            try:
                return dt.date(int(m.group(3)), mon, int(m.group(2)))
            except ValueError as e:
                raise BillParseError(f"Not a calendar date: {text!r}") from e
    raise BillParseError(f"Unrecognised date: {text!r}")


def _split_inline_word(w: bx.Word) -> List[bx.Word]:
    """Split inline key:value, key=value, and attached currency/unit tokens while preserving proportional bboxes."""
    text = w.text.strip()
    if not text:
        return []
    x0, y0, x1, y1 = w.bbox
    width = max(1.0, x1 - x0)

    def _sub_word(sub: str, start_idx: int, end_idx: int) -> bx.Word:
        n = max(1, len(text))
        sx0 = round(x0 + width * (start_idx / n), 2)
        sx1 = round(x0 + width * (end_idx / n), 2)
        if sx1 <= sx0:
            sx1 = round(sx0 + 0.5, 2)
        return bx.Word(sub, (sx0, y0, sx1, y1), w.confidence)

    # 1. Inline key:value or key=value (avoid splitting URLs or ISO timestamps like 12:30)
    for sep in (":", "="):
        if sep in text and not text.startswith(("http:", "https:")):
            idx = text.find(sep)
            left = text[:idx].strip()
            right = text[idx + 1:].strip()
            if left and right and not (left.isdigit() and right.isdigit()):
                out: List[bx.Word] = [_sub_word(left, 0, idx)]
                right_word = _sub_word(right, idx + 1, len(text))
                out.extend(_split_inline_word(right_word))
                return out

    # 2. Attached currency/unit around a number (e.g. "14400kWh", "৳1,25,000/-", "১২,৫০০কি.ও.ঘ.")
    nfc = unicodedata.normalize("NFC", text)
    m = _ATTACHED_UNIT_REGEX.fullmatch(nfc)
    if m and (m.group("prefix") or m.group("suffix") or nfc.endswith("/-")):
        num_str = m.group("num")
        prefix = m.group("prefix") or ""
        suffix = m.group("suffix") or ""
        unit_tok = suffix or ("BDT" if prefix == "৳" else "")
        num_start = m.start("num")
        num_end = m.end("num")
        words = [_sub_word(num_str, num_start, num_end)]
        if unit_tok:
            u_start = m.start("suffix") if suffix else 0
            u_end = m.end("suffix") if suffix else max(1, num_start)
            words.append(_sub_word(unit_tok, u_start, u_end))
        return words

    return [w]


def _preprocess_document_words(doc: bx.Document) -> bx.Document:
    """Return a copy of Document with inline key:value and attached unit tokens cleanly separated."""
    new_pages = []
    for pg in doc.pages:
        expanded: List[bx.Word] = []
        for w in pg.words:
            expanded.extend(_split_inline_word(w))
        new_pages.append(bx.Page(pg.number, tuple(expanded)))
    return bx.Document(tuple(new_pages), doc.source)


def _lines_adaptive(doc: bx.Document, skew_tolerant: bool) -> List[bx._Line]:
    """Cluster words into reading-order lines. When skew_tolerant=True, uses center-y adaptive clustering."""
    if not skew_tolerant:
        return bx._lines(doc)
    out: List[bx._Line] = []
    for page in doc.pages:
        if not page.words:
            continue
        heights = sorted(max(w.bbox[3] - w.bbox[1], 1.0) for w in page.words)
        med_h = heights[len(heights) // 2]
        # Tolerate OCR vertical jitter up to ~0.85 * median height while preserving multi-row separation
        tol = max(4.5, 0.85 * med_h)

        # Sort by vertical center then horizontal x0
        ordered = sorted(page.words, key=lambda w: ((w.bbox[1] + w.bbox[3]) * 0.5, w.bbox[0]))
        clusters: List[Tuple[float, List[bx.Word]]] = []
        for w in ordered:
            cy = (w.bbox[1] + w.bbox[3]) * 0.5
            placed = False
            # Match against nearest existing cluster center within tolerance
            best_idx = None
            best_dist = tol + 1.0
            for idx, (mean_cy, grp) in enumerate(clusters):
                dist = abs(cy - mean_cy)
                if dist <= tol and dist < best_dist:
                    best_dist = dist
                    best_idx = idx
            if best_idx is not None:
                mean_cy, grp = clusters[best_idx]
                grp.append(w)
                new_mean = sum((x.bbox[1] + x.bbox[3]) * 0.5 for x in grp) / len(grp)
                clusters[best_idx] = (new_mean, grp)
                placed = True
            if not placed:
                clusters.append((cy, [w]))
        clusters.sort(key=lambda item: item[0])
        for _, grp in clusters:
            grp.sort(key=lambda w: w.bbox[0])
            line = bx._Line(page.number, grp)
            line.tokens = [normalise_token(w.text) for w in grp]
            out.append(line)
    return out


def _get_bilingual_fallback_profile() -> dict:
    """Generic review-only EN/BN utility fallback profile used ONLY when no approved utility profile matched."""
    global _FALLBACK_PROFILE_CACHE
    if _FALLBACK_PROFILE_CACHE is not None:
        return _FALLBACK_PROFILE_CACHE
    params, groups, rulesets = bp.repo_catalog(bp.PROFILE_DIR)
    doc = {
        "schema": bp.SCHEMA_PROFILE,
        "profile_key": "generic-bilingual-fallback",
        "issuer": "Unconfigured issuer (review-only bilingual anchor fallback)",
        "document_type": "electricity_ht",
        "layout_version": "fallback-04a-1",
        "languages": ["en", "bn"],
        "effective_from": "2020-01-01",
        "detect": {"all_of": [], "any_of": []},
        "sections": {"meter": {"repeat_anchor": ["Meter No", "মিটার নং"]}},
        "fields": [
            {"key": "account.number", "required": True, "hints": [{"anchor": ["Account No", "হিসাব নং"], "take": "value"}]},
            {"key": "bill.number", "hints": [{"anchor": ["Bill No", "বিল নং"], "take": "value"}]},
            {"key": "period.start", "required": True, "hints": [{"anchor": ["Period From", "তারিখ হতে"]}]},
            {"key": "period.end", "required": True, "hints": [{"anchor": ["Period To", "তারিখ পর্যন্ত"]}]},
            {"key": "energy.kwh.total", "required": True, "unit": "kWh", "hints": [{"anchor": ["Total Energy", "মোট বিদ্যুৎ"]}]},
            {"key": "cost.total", "unit": "BDT", "hints": [{"anchor": ["Amount Payable", "মোট বিল"]}]},
            {"key": "meter.serial", "hints": [{"anchor": ["Meter No", "মিটার নং"], "take": "value"}]},
            {"key": "meter.multiplier", "hints": [{"anchor": ["MF", "গুণক"]}]},
            {"key": "demand.kw.max", "unit": "kW", "hints": [{"anchor": ["Max Demand", "সর্বোচ্চ চাহিদা"]}]},
            {"key": "gas.volume.measured", "unit": "m3", "hints": [{"anchor": ["Measured Volume", "মাপা গ্যাস"]}]},
            {"key": "gas.volume.corrected", "unit": "m3", "hints": [{"anchor": ["Billed Volume", "সংশোধিত গ্যাস"]}]},
        ],
        "rulesets": ["period"],
    }
    _FALLBACK_PROFILE_CACHE = bp.validate_profile(doc, params, groups, rulesets)
    return _FALLBACK_PROFILE_CACHE


def _all_anchor_phrases(profile: dict) -> List[List[str]]:
    phrases: List[List[str]] = []
    seen = set()
    for f in profile.get("fields") or []:
        for h in f.get("hints") or []:
            for a in h.get("anchor") or []:
                toks = [t for t in (normalise_token(p) for p in a.split()) if t]
                if toks and tuple(toks) not in seen:
                    seen.add(tuple(toks))
                    phrases.append(toks)
    for sec in (profile.get("sections") or {}).values():
        for a in sec.get("repeat_anchor") or []:
            toks = [t for t in (normalise_token(p) for p in a.split()) if t]
            if toks and tuple(toks) not in seen:
                seen.add(tuple(toks))
                phrases.append(toks)
    phrases.sort(key=len, reverse=True)
    return phrases


def _next_anchor_index(tokens: Sequence[str], start: int, all_anchors: Sequence[Sequence[str]]) -> int:
    """Return index of the earliest anchor starting at or after `start`, or `len(tokens)` if none."""
    n = len(tokens)
    for idx in range(start, n):
        for phrase in all_anchors:
            plen = len(phrase)
            if idx + plen <= n and list(tokens[idx:idx + plen]) == list(phrase):
                return idx
    return n


def _extract_unit_after(
    line: bx._Line,
    j: int,
    stop: int,
    p: bp.Parameter,
    strict_unit_validation: bool,
) -> Tuple[Optional[str], Optional[str]]:
    """Return (resolved_unit, invalid_unit_raw). If a printed unit violates `p.dimension`, flags invalid_unit_raw."""
    if j >= stop or j >= len(line.words):
        return None, None
    raw_tok = line.words[j].text.strip(" ,;()/-–—")
    # 1. Exact match against parameter allowed/canonical units
    for u in p.allowed_units + ((p.canonical_unit,) if p.canonical_unit else ()):
        if raw_tok.casefold() == u.casefold():
            return u, None
    # 2. Alias map lookup (EN + BN + currency)
    mapped = _normalize_unit_token(raw_tok)
    if mapped is not None:
        if p.dimension and bp.unit_dimension_ok(mapped, p.dimension):
            return mapped, None
        if strict_unit_validation:
            return None, raw_tok
    return None, None


def _take_candidate(
    line: bx._Line,
    after: int,
    stop: int,
    p: bp.Parameter,
    take: str,
    extended_dates: bool,
    strict_unit_validation: bool,
    include_unit_bbox: bool = False,
) -> Optional[Tuple[str, List[bx.Word], Optional[str], Optional[str]]]:
    """Return (raw_text, value_words, resolved_unit, invalid_unit_raw) within [after, stop) or None."""
    rest = line.words[after:stop]
    if not rest:
        return None
    if take == "rest":
        return " ".join(w.text for w in rest), list(rest), None, None
    if p.dtype == "date":
        date_fn = parse_date_extended if extended_dates else parse_date
        for n in range(1, min(4, len(rest)) + 1):
            raw = " ".join(w.text for w in rest[:n])
            try:
                date_fn(raw)
                return raw, list(rest[:n]), None, None
            except BillParseError:
                continue
        return None
    if p.dtype in bp.NUMERIC:
        for j, w in enumerate(rest):
            try:
                parse_number(w.text)
            except BillParseError:
                continue
            unit_idx = after + j + 1
            unit, invalid_u = _extract_unit_after(line, unit_idx, stop, p, strict_unit_validation)
            words = [w]
            if include_unit_bbox and (unit is not None or invalid_u is not None) and unit_idx < stop and unit_idx < len(line.words):
                words.append(line.words[unit_idx])
            return w.text, words, unit, invalid_u
        return None
    return rest[0].text, [rest[0]], None, None


def _evidence_ref(doc_sha: str, page: Optional[int], bbox: Optional[Tuple[float, float, float, float]]) -> str:
    p_str = f"p{page}" if page is not None else "p0"
    if bbox is not None:
        b_str = f"@{int(round(bbox[0]))},{int(round(bbox[1]))},{int(round(bbox[2]))},{int(round(bbox[3]))}"
    else:
        b_str = "@none"
    return f"doc:{doc_sha[:16]}:{p_str}{b_str}"


def _doc_sha(doc: bx.Document) -> str:
    h = hashlib.sha256()
    h.update(doc.source.encode("utf-8"))
    for p in doc.pages:
        h.update(f"|p{p.number}|".encode("utf-8"))
        for w in p.words:
            h.update(f"{w.text}:{w.bbox[0]:.1f},{w.bbox[1]:.1f};".encode("utf-8"))
    return h.hexdigest()


# -------------------------------------------------------------------------------------------------
# Adapter 1: Baseline (exact unmodified bill_extract.extract)
# -------------------------------------------------------------------------------------------------

def run_baseline_profile_v1(
    doc: bx.Document,
    profile_def: Optional[dict],
    profile_key: Optional[str] = None,
    document_sha256: Optional[str] = None,
) -> DocumentExtractionResult:
    t0 = time.perf_counter()
    sha = document_sha256 or _doc_sha(doc)
    coord_space = _coord_space_for(doc.source)
    prof = profile_def if profile_def is not None else _EMPTY_PROFILE

    rows = bx.extract(doc, prof)
    findings: List[Dict[str, object]] = []
    if profile_def is not None:
        _, findings = bx.evaluate_bill([r for r in rows if r.key is not None], prof)
    else:
        findings = [{"code": "UNKNOWN_PROFILE", "blocking": True, "group_index": "", "rule": "UNKNOWN_PROFILE",
                     "detail": "No approved profile matched this document"}]

    proposals: List[ExtractedFieldProposal] = []
    unmapped = 0
    for r in rows:
        if r.key is None or r.status == "unmapped":
            unmapped += 1
            continue
        val_str = _format_value(r.value)
        if val_str is None:
            proposals.append(ExtractedFieldProposal(
                parameter_key=r.key,
                group_index=r.group_index,
                state="invalid",
                value=None,
                unit=r.unit,
                raw_text=r.raw_text,
                page=r.page,
                bbox=r.bbox,
                coord_space=coord_space,
                extraction_method="baseline_profile_v1",
                extraction_version="1.0.0",
                evidence_ref=_evidence_ref(sha, r.page, r.bbox),
                model_confidence=r.confidence,
                abstain_reason="UNPARSABLE_VALUE",
            ))
        else:
            proposals.append(ExtractedFieldProposal(
                parameter_key=r.key,
                group_index=r.group_index,
                state="extracted",
                value=val_str,
                unit=r.unit,
                raw_text=r.raw_text,
                page=r.page,
                bbox=r.bbox,
                coord_space=coord_space,
                extraction_method="baseline_profile_v1",
                extraction_version="1.0.0",
                evidence_ref=_evidence_ref(sha, r.page, r.bbox),
                model_confidence=r.confidence,
            ))

    extracted_count = sum(1 for f in proposals if f.state == "extracted")
    status = "partial" if (profile_def is None or extracted_count == 0 or any(f.get("blocking") for f in findings)) else "succeeded"
    if extracted_count == 0 and profile_def is None:
        status = "partial"
    return DocumentExtractionResult(
        status=status,
        extraction_method="baseline_profile_v1",
        extraction_version="1.0.0",
        document_sha256=sha,
        profile_key=profile_key or (profile_def.get("profile_key") if profile_def else None),
        coord_space=coord_space,
        fields=proposals,
        unmapped_count=unmapped,
        findings=findings,
        warnings=["UNCONFIGURED_PROFILE: no approved profile matched"] if profile_def is None else [],
        latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
    )


# -------------------------------------------------------------------------------------------------
# Shared structured extraction engine for Candidate A and Candidate B
# -------------------------------------------------------------------------------------------------

def _run_structured_candidate(
    doc: bx.Document,
    profile_def: Optional[dict],
    *,
    method_name: str,
    version: str,
    profile_key: Optional[str],
    document_sha256: Optional[str],
    skew_tolerant: bool,
    cross_col_stop: bool,
    strict_unit_validation: bool,
    detect_ambiguity: bool,
    emit_missing: bool,
    abstain_low_ocr: bool,
    allow_unknown_fallback: bool,
) -> DocumentExtractionResult:
    t0 = time.perf_counter()
    sha = document_sha256 or _doc_sha(doc)
    coord_space = _coord_space_for(doc.source)
    warnings: List[str] = []

    using_fallback = False
    if profile_def is None:
        if allow_unknown_fallback:
            prof = _get_bilingual_fallback_profile()
            using_fallback = True
            warnings.append("UNKNOWN_PROFILE_FALLBACK: review-only bilingual anchor proposals; assign an approved utility profile before posting")
        else:
            prof = _EMPTY_PROFILE
            warnings.append("UNCONFIGURED_PROFILE: no approved profile matched")
    else:
        prof = profile_def

    prep_doc = _preprocess_document_words(doc)
    lines = _lines_adaptive(prep_doc, skew_tolerant=skew_tolerant)
    params = bx.profile_parameters(prof)
    groups = prof["groups"]
    all_anchors = _all_anchor_phrases(prof) if cross_col_stop else []

    def instances(group: str) -> List[Tuple[str, int, int]]:
        if group == "bill":
            return [("", 0, len(lines) - 1)] if lines else [("", 0, -1)]
        out: List[Tuple[str, int, int]] = []
        for ppath, start, end in instances(groups[group]):
            prefix = f"{ppath}/" if ppath else ""
            anchors = prof["sections"].get(group, {}).get("repeat_anchor") or []
            if not anchors:
                out.append((f"{prefix}{group}:1", start, end))
                continue
            starts = [i for i in range(start, end + 1) if any(bx._find(lines[i].tokens, a) for a in anchors)]
            for n, s in enumerate(starts, start=1):
                stop = starts[n] - 1 if n < len(starts) else end
                out.append((f"{prefix}{group}:{n}", s, stop))
        return out

    used_ids = set()
    proposals: List[ExtractedFieldProposal] = []
    eval_rows: List[bx.Extracted] = []

    # 1. Tables (preserving 100% parity with bill_extract table extraction)
    for t in prof.get("tables") or []:
        for ppath, start, end in instances(groups[t["group"]]):
            header = next((i for i in range(start, end + 1)
                           if all(bx._find(lines[i].tokens, h) for h in t["header"])), None)
            if header is None:
                continue
            label_key, n = t["label"]["key"], 0
            for i in range(header + 1, end + 1):
                line = lines[i]
                if any(bx._find(line.tokens, e) for e in t["end"]):
                    break
                band = None
                for value, names in t["label"]["values"].items():
                    for name in names:
                        hit = bx._find(line.tokens, name)
                        if hit and hit[0] == 0:
                            band = (value, hit[1])
                if band is None:
                    break
                n += 1
                path = f"{ppath}/{t['group']}:{n}" if ppath else f"{t['group']}:{n}"
                lbl_words = line.words[:band[1]]
                used_ids.update(id(w) for w in lbl_words)
                lbl_box = bx._bbox(lbl_words)
                lbl_conf = bx._confidence(lbl_words, prep_doc.source)
                proposals.append(ExtractedFieldProposal(
                    parameter_key=label_key, group_index=path, state="extracted",
                    value=str(band[0]), unit=None, raw_text=line.text, page=line.page,
                    bbox=lbl_box, coord_space=coord_space, extraction_method=method_name,
                    extraction_version=version, evidence_ref=_evidence_ref(sha, line.page, lbl_box),
                    model_confidence=lbl_conf,
                ))
                eval_rows.append(bx.Extracted(label_key, path, line.text, band[0], None, line.page, lbl_box, prep_doc.source, lbl_conf))

                numbers = []
                for j in range(band[1], len(line.words)):
                    try:
                        parse_number(line.words[j].text)
                        numbers.append(j)
                    except BillParseError:
                        continue
                for key, j in zip(t["columns"], numbers):
                    p = params[key]
                    w = line.words[j]
                    unit, _ = _extract_unit_after(line, j + 1, len(line.words), p, False)
                    try:
                        val_obj, canon = bx.normalise(p, w.text, unit)
                        val_str = _format_value(val_obj)
                    except (BillParseError, ValueError, ArithmeticError):
                        val_obj, canon, val_str = None, p.canonical_unit, None
                    used_ids.add(id(w))
                    conf = bx._confidence([w], prep_doc.source)
                    if val_str is not None:
                        proposals.append(ExtractedFieldProposal(
                            parameter_key=key, group_index=path, state="extracted",
                            value=val_str, unit=canon, raw_text=line.text, page=line.page,
                            bbox=w.bbox, coord_space=coord_space, extraction_method=method_name,
                            extraction_version=version, evidence_ref=_evidence_ref(sha, line.page, w.bbox),
                            model_confidence=conf,
                        ))
                        eval_rows.append(bx.Extracted(key, path, line.text, val_obj, canon, line.page, w.bbox, prep_doc.source, conf))

    # 2. Anchored fields
    for f in prof.get("fields") or []:
        p = params[f["key"]]
        for path, start, end in instances(p.group):
            matches = []  # list of (kind, val_obj, val_str, canon_unit, raw_line, words, page, box, conf, reason)
            anchor_seen_on_line: Optional[Tuple[bx._Line, Tuple[int, int]]] = None

            for hint in f["hints"]:
                for i in range(start, end + 1):
                    line = lines[i]
                    for anchor in hint["anchor"]:
                        hit = bx._find(line.tokens, anchor)
                        if hit is None:
                            continue
                        if anchor_seen_on_line is None:
                            anchor_seen_on_line = (line, hit)
                        if hint["take"] == "flag":
                            words = list(line.words[hit[0]:hit[1]])
                            box = bx._bbox(words)
                            conf = bx._confidence(words, prep_doc.source)
                            matches.append(("extracted", True, "true", None, line.text, words, line.page, box, conf, None))
                            break
                        target, after = line, hit[1]
                        if hint["direction"] == "below":
                            if i + 1 > end:
                                continue
                            target, after = lines[i + 1], 0
                        stop = _next_anchor_index(target.tokens, after, all_anchors) if cross_col_stop else len(target.words)
                        got = _take_candidate(
                            target, after, stop, p, hint["take"],
                            extended_dates=True,
                            strict_unit_validation=strict_unit_validation,
                            include_unit_bbox=strict_unit_validation,
                        )
                        if got is None:
                            continue
                        raw_val, words, unit, invalid_unit = got
                        box = bx._bbox(words)
                        conf = bx._confidence(words, prep_doc.source)
                        if invalid_unit is not None:
                            matches.append((
                                "invalid", None, None, p.canonical_unit, target.text, words,
                                target.page, box, conf, f"UNIT_MISMATCH:{invalid_unit}",
                            ))
                            continue
                        try:
                            if p.dtype == "date":
                                val_obj = parse_date_extended(raw_val)
                                canon = None
                            else:
                                val_obj, canon = bx.normalise(p, raw_val, unit or f.get("unit"))
                            val_str = _format_value(val_obj)
                            if val_str is None:
                                raise BillParseError("Empty normalized value")
                            matches.append((
                                "extracted", val_obj, val_str, canon, target.text, words,
                                target.page, box, conf, None,
                            ))
                        except (BillParseError, ValueError, ArithmeticError):
                            matches.append((
                                "invalid", None, None, p.canonical_unit, target.text, words,
                                target.page, box, conf, "UNPARSABLE_VALUE",
                            ))
                        if not detect_ambiguity:
                            break
                    if matches and not detect_ambiguity:
                        break
                if matches and not detect_ambiguity:
                    break

            # Resolve collected matches for this (field, group_index)
            if not matches:
                if p.dtype == "boolean":
                    proposals.append(ExtractedFieldProposal(
                        parameter_key=p.key, group_index=path, state="extracted",
                        value="false", unit=None, raw_text="", page=None, bbox=None,
                        coord_space=coord_space, extraction_method=method_name,
                        extraction_version=version, evidence_ref=_evidence_ref(sha, None, None),
                    ))
                    eval_rows.append(bx.Extracted(p.key, path, "", False, None, None, None, prep_doc.source))
                elif emit_missing and (anchor_seen_on_line is not None or f.get("required")):
                    a_line = anchor_seen_on_line[0] if anchor_seen_on_line else None
                    a_words = a_line.words[anchor_seen_on_line[1][0]:anchor_seen_on_line[1][1]] if anchor_seen_on_line else []
                    a_box = bx._bbox(a_words) if a_words else None
                    proposals.append(ExtractedFieldProposal(
                        parameter_key=p.key, group_index=path, state="missing",
                        value=None, unit=p.canonical_unit,
                        raw_text=a_line.text if a_line else "",
                        page=a_line.page if a_line else None,
                        bbox=a_box,
                        coord_space=coord_space, extraction_method=method_name,
                        extraction_version=version,
                        evidence_ref=_evidence_ref(sha, a_line.page if a_line else None, a_box),
                        abstain_reason="MISSING_VALUE" if anchor_seen_on_line else "ANCHOR_NOT_FOUND",
                    ))
                continue

            # Check invalid units / unparsable candidates first if no valid extracted match exists
            valid_matches = [m for m in matches if m[0] == "extracted"]
            invalid_matches = [m for m in matches if m[0] == "invalid"]

            if not valid_matches and invalid_matches:
                m = invalid_matches[0]
                _, _, _, canon, raw_l, words, page, box, conf, reason = m
                used_ids.update(id(w) for w in words)
                proposals.append(ExtractedFieldProposal(
                    parameter_key=p.key, group_index=path, state="invalid",
                    value=None, unit=canon, raw_text=raw_l, page=page, bbox=box,
                    coord_space=coord_space, extraction_method=method_name,
                    extraction_version=version, evidence_ref=_evidence_ref(sha, page, box),
                    model_confidence=conf, abstain_reason=reason or "INVALID_VALUE",
                ))
                continue

            # Check ambiguity across distinct normalized values when enabled
            distinct_vals: List[str] = []
            for m in valid_matches:
                if m[2] not in distinct_vals:
                    distinct_vals.append(m[2])

            if detect_ambiguity and len(distinct_vals) >= 2:
                first = valid_matches[0]
                _, _, _, canon, raw_l, words, page, box, conf, _ = first
                for m in valid_matches:
                    used_ids.update(id(w) for w in m[5])
                proposals.append(ExtractedFieldProposal(
                    parameter_key=p.key, group_index=path, state="ambiguous",
                    value=None, unit=canon, raw_text=raw_l, page=page, bbox=box,
                    coord_space=coord_space, extraction_method=method_name,
                    extraction_version=version, evidence_ref=_evidence_ref(sha, page, box),
                    model_confidence=conf,
                    abstain_reason="CONFLICTING_CANDIDATES",
                    candidates_observed=distinct_vals[:10],
                ))
                continue

            # Single consistent value — check OCR confidence abstention gate
            chosen = valid_matches[0]
            _, val_obj, val_str, canon, raw_l, words, page, box, conf, _ = chosen
            used_ids.update(id(w) for w in words)
            thresh = _OCR_THRESHOLDS.get(p.key, _DEFAULT_OCR_THRESHOLD)
            if abstain_low_ocr and prep_doc.source == "ocr" and conf is not None and conf < thresh:
                proposals.append(ExtractedFieldProposal(
                    parameter_key=p.key, group_index=path, state="abstained",
                    value=None, unit=canon, raw_text=raw_l, page=page, bbox=box,
                    coord_space=coord_space, extraction_method=method_name,
                    extraction_version=version, evidence_ref=_evidence_ref(sha, page, box),
                    model_confidence=conf,
                    abstain_reason=f"LOW_OCR_CONFIDENCE:{conf:.2f}<{thresh:.2f}",
                ))
                continue

            proposals.append(ExtractedFieldProposal(
                parameter_key=p.key, group_index=path, state="extracted",
                value=val_str, unit=canon, raw_text=raw_l, page=page, bbox=box,
                coord_space=coord_space, extraction_method=method_name,
                extraction_version=version, evidence_ref=_evidence_ref(sha, page, box),
                model_confidence=conf,
            ))
            eval_rows.append(bx.Extracted(p.key, path, raw_l, val_obj, canon, page, box, prep_doc.source, conf))

    # Count unmapped numeric tokens
    unmapped = 0
    for line in lines:
        for w in line.words:
            if id(w) in used_ids:
                continue
            try:
                parse_number(w.text)
                unmapped += 1
            except BillParseError:
                continue

    findings: List[Dict[str, object]] = []
    if profile_def is not None:
        _, findings = bx.evaluate_bill(eval_rows, prof)
    else:
        findings = [{"code": "UNKNOWN_PROFILE", "blocking": True, "group_index": "", "rule": "UNKNOWN_PROFILE",
                     "detail": "No approved profile matched this document"}]

    has_non_extracted = any(f.state != "extracted" for f in proposals)
    extracted_count = sum(1 for f in proposals if f.state == "extracted")
    if extracted_count == 0 and not proposals:
        status = "partial"
    elif using_fallback or has_non_extracted or any(f.get("blocking") for f in findings):
        status = "partial"
    else:
        status = "succeeded"

    return DocumentExtractionResult(
        status=status,
        extraction_method=method_name,
        extraction_version=version,
        document_sha256=sha,
        profile_key=profile_key or (profile_def.get("profile_key") if profile_def else None),
        coord_space=coord_space,
        fields=proposals,
        unmapped_count=unmapped,
        findings=findings,
        warnings=warnings,
        latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
    )


def run_candidate_a_token_norm_v1(
    doc: bx.Document,
    profile_def: Optional[dict],
    profile_key: Optional[str] = None,
    document_sha256: Optional[str] = None,
) -> DocumentExtractionResult:
    return _run_structured_candidate(
        doc, profile_def,
        method_name="candidate_a_token_norm_v1",
        version="1.0.0",
        profile_key=profile_key,
        document_sha256=document_sha256,
        skew_tolerant=False,
        cross_col_stop=False,
        strict_unit_validation=False,
        detect_ambiguity=False,
        emit_missing=False,
        abstain_low_ocr=False,
        allow_unknown_fallback=False,
    )


def run_candidate_b_layout_guarded_v1(
    doc: bx.Document,
    profile_def: Optional[dict],
    profile_key: Optional[str] = None,
    document_sha256: Optional[str] = None,
) -> DocumentExtractionResult:
    return _run_structured_candidate(
        doc, profile_def,
        method_name="candidate_b_layout_guarded_v1",
        version="1.0.0",
        profile_key=profile_key,
        document_sha256=document_sha256,
        skew_tolerant=True,
        cross_col_stop=True,
        strict_unit_validation=True,
        detect_ambiguity=True,
        emit_missing=True,
        abstain_low_ocr=True,
        allow_unknown_fallback=True,
    )


ADAPTERS = {
    "baseline_profile_v1": run_baseline_profile_v1,
    "candidate_a_token_norm_v1": run_candidate_a_token_norm_v1,
    "candidate_b_layout_guarded_v1": run_candidate_b_layout_guarded_v1,
}


def extract_document_suggestions(
    *,
    organization_id: str,
    bill_id: str,
    document_sha256: str,
    doc: bx.Document,
    profile_def: Optional[dict],
    profile_key: Optional[str] = None,
    method: Optional[str] = None,
) -> DocumentExtractionResult:
    """Tenant-scoped, idempotent, review-only document extraction helper (never logs document contents)."""
    chosen = method or DEFAULT_METHOD
    if chosen not in ADAPTERS:
        raise ValueError(f"Unsupported extraction method {chosen!r}; allowed: {', '.join(sorted(ADAPTERS))}")
    prof_sig = bp.content_sha256(profile_def)[:16] if profile_def else "none"
    cache_key = (organization_id, bill_id, document_sha256, prof_sig, chosen)

    with _CACHE_LOCK:
        cached = _SUGGESTION_CACHE.get(cache_key)
        if cached is not None:
            _SUGGESTION_CACHE.move_to_end(cache_key)
            return cached

    result = ADAPTERS[chosen](doc, profile_def, profile_key=profile_key, document_sha256=document_sha256)

    with _CACHE_LOCK:
        _SUGGESTION_CACHE[cache_key] = result
        _SUGGESTION_CACHE.move_to_end(cache_key)
        while len(_SUGGESTION_CACHE) > _CACHE_MAX:
            _SUGGESTION_CACHE.popitem(last=False)

    # Structured metadata only — NEVER log document text, field values, or raw snippets
    log.info(
        "doc_intel_extract org_id=%s bill_id=%s method=%s status=%s fields=%d latency_ms=%.2f",
        organization_id, bill_id, chosen, result.status, len(result.fields), result.latency_ms,
    )
    return result


def get_document_intelligence_status() -> DocumentIntelligenceStatus:
    """Return honest capability & readiness status for local/optional document intelligence engines."""
    ocr_ready, ocr_msg, _ = _safe_check_tesseract()
    vision_enabled = is_vision_llm_enabled()
    real_dir = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "real_samples"
    real_count = len(list(real_dir.rglob("*.expected.yaml"))) if real_dir.is_dir() else 0

    engines = [
        EngineCapabilityState(
            id="baseline_profile_v1",
            label="Deterministic Profile Extractor (Baseline)",
            version="1.0.0",
            status="available",
            is_default=(DEFAULT_METHOD == "baseline_profile_v1"),
            local_only=True,
            reason="Offline YAML profile anchor + table parser over local PDF text or OCR words.",
        ),
        EngineCapabilityState(
            id="candidate_a_token_norm_v1",
            label="EN/BN Token & Date Normalizer (Candidate A)",
            version="1.0.0",
            status="experimental",
            is_default=(DEFAULT_METHOD == "candidate_a_token_norm_v1"),
            local_only=True,
            reason="Adds attached-unit splitting, Bangla unit/currency aliases, and expanded EN/BN dates.",
        ),
        EngineCapabilityState(
            id="candidate_b_layout_guarded_v1",
            label="Layout-Guarded Bilingual Extractor (Candidate B)",
            version="1.0.0",
            status="available" if DEFAULT_METHOD == "candidate_b_layout_guarded_v1" else "experimental",
            is_default=(DEFAULT_METHOD == "candidate_b_layout_guarded_v1"),
            local_only=True,
            reason="Adds skew-tolerant clustering, cross-column boundaries, strict unit validation, conflict ambiguity, and OCR confidence abstention.",
        ),
        EngineCapabilityState(
            id="local_tesseract_ocr",
            label="Local Tesseract OCR (ben+eng)",
            version="5.x",
            status="available" if ocr_ready else "unavailable",
            is_default=False,
            local_only=True,
            reason=ocr_msg[:390],
        ),
        EngineCapabilityState(
            id="vision_llm_fallback",
            label="Optional Vision-LLM Fallback",
            version="gated",
            status="configured" if vision_enabled else "unavailable",
            is_default=False,
            local_only=False,
            reason=(
                "Enabled with signed processing terms ref; literal grounding check mandatory."
                if vision_enabled
                else "Disabled by default (requires ESG_LLM_EXTRACTION_ENABLED=true and signed ESG_LLM_PROCESSING_TERMS_REF)."
            ),
        ),
    ]
    return DocumentIntelligenceStatus(
        default_method=DEFAULT_METHOD,
        available_methods=list(ADAPTERS.keys()),
        real_world_samples_count=real_count,
        engines=engines,
    )
