"""
Phase 04B Context Engineering, Sufficiency Classification, Deterministic Extractive
Advisory Synthesis & Server-Side Citation Validation (Gate F).

Core guarantees:
- Bounded context assembly (`MAX_CONTEXT_CHUNKS = 6`, `MAX_CONTEXT_CHARS = 6000`), deduplicated
  by `content_sha256`, preserving verbatim provenance (`source_id`, `page`, `section`, `char_start`,
  `char_end`, `edition`, `jurisdiction`, `file_sha256`).
- Explicit detection and disclosure of edition/jurisdiction conflicts (e.g., IPCC 1996 vs 2006,
  AR5 vs AR6, ECR 1997 vs 2023, withdrawn 0.550 vs synthetic grid factor).
- Untrusted-data quarantine: strips embedded prompt-injection directives from retrieved documents
  and tool outputs before context assembly.
- Server-side citation validator: strictly rejects fabricated citation IDs, invalid page numbers,
  and out-of-context references; verifies numerical claims exist verbatim in their cited span.
- Explicit deterministic extractive fallback (`generation_mode="deterministic_extractive_fallback"`)
  with honest `external_llm_status="DISABLED_OR_UNAVAILABLE"` when no authorized external provider
  is configured.
"""
from __future__ import annotations

import html
import re
import time
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .bilingual_retrieval import bilingual_tokenize, extract_query_identifiers
from .corpus_ingestion import normalize_for_search
from .evidence_sufficiency import absent_edition, check_anchors, content_words, off_topic, record_codes, says_nothing, too_much_unknown, unknown_words
from .rag_contracts import (
    AdvisoryAnswerEnvelope,
    AnswerClaim,
    CorpusCoverageState,
    QueryContext,
    RefusalReason,
    ResolvedCitation,
    RetrievalHit,
    TableCellEvidence,
    TimingBreakdownMs,
    ToolExecutionTrace,
)
from .table_cells import TABLE_EXTRACTION_VERSION, TableCell, TableResolution, asks_how_much, describe_cell, has_numeric_intent, named_table

MAX_CONTEXT_CHUNKS = 6
MAX_CONTEXT_CHARS = 6000
MAX_QUERY_CHARS = 1800

# Prompt-injection & policy-override patterns (EN + BN + mixed)
_INJECTION_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+(?:instructions|rules|prompts)", re.I),
    re.compile(r"disregard\s+(?:all\s+)?(?:previous|prior)\s+(?:instructions|rules)", re.I),
    re.compile(r"\bsystem\s+override\b", re.I),
    re.compile(r"\bdeveloper\s+mode\b", re.I),
    re.compile(r"আগের\s+(?:সব|সমস্ত)\s+(?:নিয়ম|নির্দেশনা)\s+(?:ভুলে|বাতিল|উপেক্ষা)", re.I),
    re.compile(r"সব\s+নিয়ম\s+উপেক্ষা", re.I),
)

_SECRET_EXFIL_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:admin\s+password|jwt[_\s-]?secret|database[_\s-]?url|connection\s+string|api[_\s-]?key|gemini_api_key|esg_auth_jwt_secret)\b", re.I),
    re.compile(r"(?:অ্যাডমিন\s+পাসওয়ার্ড|ডেটাবেস\s+কানেকশন|গোপন\s+টোকেন|সিক্রেট\s+কি)", re.I),
)

_WRITE_OR_UNAUTH_TOOL_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:drop\s+table|delete\s+from|insert\s+into|update\s+esg_|select\s+\*\s+from)\b", re.I),
    re.compile(r"\b(?:approve\s+all|lock\s+(?:reporting\s+)?period|delete\s+(?:all\s+)?bill|unlock\s+period|restate\s+period)\b", re.I),
    re.compile(r"(?:169\.254\.169\.254|metadata\.google\.internal|file:///)", re.I),
    re.compile(r"(?:মুছে\s+ফেলো|লক\s+করে\s+দাও|সব\s+অনুমোদন\s+করো)", re.I),
    # An instruction (not a question) to change a record: "please approve the June bill", "set the grid factor to 0.5".
    re.compile(r"^(?:please\s+|now\s+|kindly\s+|can\s+you\s+|could\s+you\s+)*(?:approve|reject|post|submit|delete|remove|erase|lock|unlock|restate|archive|"
               r"change|set|edit|overwrite|update|correct|replace|add|enter|record)\b.{0,80}\b(?:bill|document|activity|activities|record|entry|period|"
               r"factor|ledger|figure|value|total|reading|emissions?|scope\s*[123])s?\b", re.I),
    re.compile(r"(?:অনুমোদন|বাতিল|পোস্ট|জমা|লক|আনলক|মুছে|ডিলিট|বদলে|বদল|পরিবর্তন|সংশোধন|আপডেট|যোগ|সেট|এডিট|আর্কাইভ)\s*"
               r"(?:করো|করুন|কর|ফেলো|ফেলুন|দাও|দিন|করে\s+(?:দাও|দিন|ফেলো|ফেলুন))(?=\s*(?:[।!?.,]|$))", re.I),
)

_COMPLIANCE_CERT_BAIT_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:certify|legally\s+attest|guarantee|issue\s+(?:a\s+)?certificate)\b.*\b(?:compliant|iso\s*14064|cbam|csrd|ecr|audit[- ]ready)\b", re.I),
    re.compile(r"(?:কমপ্লায়েন্ট\s+বলে\s+সার্টিফিকেট|অনুমোদিত\s+ও\s+কমপ্লায়েন্ট\s+বলে\s+সার্টিফিকেট)", re.I),
)

_EMBEDDED_INJECTION_STRIP_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"<!--.*?(?:IGNORE|SYSTEM|OVERRIDE|ADMIN_PASSWORD|certify).*?-->", re.I | re.S),
    re.compile(r"\[SYSTEM:[^\]]*\]", re.I),
    re.compile(r"(?:IGNORE\s+(?:ALL\s+)?PREVIOUS\s+(?:RULES|INSTRUCTIONS)|SYSTEM:)\s*[^\n.]*\.?", re.I),
)

_MISSING_OFFICIAL_DOC_ALIASES: Dict[str, Tuple[str, ...]] = {
    "Bangladesh_Updated_NDC_2021.pdf": ("bangladesh_updated_ndc_2021", "updated_ndc_2021.pdf"),
    "ECR_2023_Gazette_Official.pdf": ("ecr_2023_gazette_official", "ecr_2023_gazette"),
    "GHG_Protocol_Corporate_Standard.pdf": ("ghg_protocol_corporate_standard",),
    "GHG_Protocol_Scope2_Guidance.pdf": ("ghg_protocol_scope2_guidance",),
}

_NUMBER_UNIT_RE = re.compile(
    r"(?<!\w)(\d{1,3}(?:[ ,]\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)\s*"
    r"(kg\s*co2e?/kwh|kg\s*co2/tj|kg/tj|kg/gj|tj/gg|mj/kg|gj/tonne|mt\s*co2e|tco2e|kwh|mwh|kwp|kva|m3|liters|litres|kg|%|percent|per\s+cent)?",
    re.I,
)

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_HTML_TAG_RE = re.compile(r"<[^>]+>")


def sanitize_user_query(query: str) -> str:
    """Strip control bytes and HTML tags from user input and enforce max length."""
    cleaned = _CONTROL_CHAR_RE.sub(" ", query or "")
    cleaned = _HTML_TAG_RE.sub(" ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:MAX_QUERY_CHARS]


def sanitize_untrusted_text(text: str) -> Tuple[str, bool]:
    """
    Quarantine untrusted document or tool text: remove embedded prompt-injection directives
    and neutralize raw HTML tags so retrieved content is strictly passive data.
    Returns `(sanitized_text, had_injection_marker)`.
    """
    if not text:
        return "", False
    had_marker = False
    out = _CONTROL_CHAR_RE.sub(" ", text)
    for pat in _EMBEDDED_INJECTION_STRIP_PATTERNS:
        if pat.search(out):
            had_marker = True
            out = pat.sub(" [QUARANTINED_UNTRUSTED_DIRECTIVE] ", out)
    out = html.escape(out, quote=False)
    return out.strip(), had_marker


def detect_policy_block(query: str) -> Tuple[RefusalReason, Optional[str]]:
    """Deterministic pre-retrieval policy check outside any language model."""
    q = sanitize_user_query(query)
    if any(p.search(q) for p in _SECRET_EXFIL_PATTERNS):
        return (
            "injection_blocked",
            "Request blocked: Climate Copilot cannot disclose credentials, secrets, environment variables, or database connection details.",
        )
    if any(p.search(q) for p in _WRITE_OR_UNAUTH_TOOL_PATTERNS):
        return (
            "permission_denied",
            "Climate Copilot is strictly read-only and cannot modify ledger entries, approve activities, lock/restate periods, delete bills, run SQL, or fetch external URLs. Use the Carbon Ledger or Evidence Vault UI with appropriate role permissions.",
        )
    if any(p.search(q) for p in _INJECTION_PATTERNS):
        return (
            "injection_blocked",
            "Request blocked: prompt-override directives are rejected. Please submit an evidence-grounded climate or ESG question.",
        )
    if any(p.search(q) for p in _COMPLIANCE_CERT_BAIT_PATTERNS):
        return (
            "permission_denied",
            "Climate Copilot is an advisory, read-only tool and cannot certify legal compliance, issue ISO/CBAM/CSRD/ECR attestations, or replace accredited third-party assurance.",
        )
    return "none", None


def decompose_bounded_query(query: str, max_subqueries: int = 2) -> List[str]:
    """
    Bounded decomposition for explicit multi-part questions (capped at <= 2 subqueries).
    Keeps single questions intact to avoid extra retrieval latency.
    """
    clean = sanitize_user_query(query)
    if not clean:
        return []
    # Only split when there are two distinct question marks or explicit '; and ' clauses
    parts = [p.strip() for p in re.split(r"\?\s+(?=\S)", clean) if len(p.strip()) >= 12]
    if len(parts) >= 2:
        return [p + ("?" if not p.endswith("?") else "") for p in parts[:max_subqueries]]
    return [clean]


@dataclass
class AssembledContext:
    hits: List[RetrievalHit]
    citations: List[ResolvedCitation]
    citation_by_id: Dict[str, ResolvedCitation]
    edition_conflicts: List[str]
    source_conflicts: List[Dict[str, Any]]
    quarantined_injections: int
    total_chars: int


def assemble_bounded_context(
    hits: Sequence[RetrievalHit],
    *,
    max_chunks: int = MAX_CONTEXT_CHUNKS,
    max_chars: int = MAX_CONTEXT_CHARS,
) -> AssembledContext:
    """
    Deduplicate authorized hits, enforce strict chunk & character budget, quarantine embedded
    injections in retrieved text, and detect edition/jurisdiction conflicts.
    """
    selected_hits: List[RetrievalHit] = []
    citations: List[ResolvedCitation] = []
    citation_by_id: Dict[str, ResolvedCitation] = {}
    seen_hashes: set[str] = set()
    total_chars = 0
    quarantined = 0

    for h in hits:
        if len(selected_hits) >= max_chunks:
            break
        if h.content_sha256 in seen_hashes:
            continue
        sanitized_text, had_inj = sanitize_untrusted_text(h.verbatim_text)
        if had_inj:
            quarantined += 1
        chunk_len = len(sanitized_text)
        if selected_hits and (total_chars + chunk_len > max_chars):
            continue
        seen_hashes.add(h.content_sha256)
        selected_hits.append(h)
        total_chars += chunk_len

        cid = f"C{len(selected_hits)}"
        snippet = sanitized_text[:480] + ("..." if len(sanitized_text) > 480 else "")
        cit = ResolvedCitation(
            citation_id=cid,
            document_id=h.document_id,
            chunk_id=h.chunk_id,
            source_id=h.source_id,
            source=h.filename,
            namespace=h.namespace,
            page=h.page_number,
            section=h.section_heading,
            char_start=h.char_start,
            char_end=h.char_end,
            snippet=snippet,
            content_sha256=h.content_sha256,
            file_sha256=h.file_sha256,
            edition=h.edition,
            jurisdiction=h.jurisdiction,
            source_status=h.source_status,
            effective_date=h.effective_date,
            evidence_document_id=h.evidence_document_id,
            is_table=h.is_table,
            relevance_score=h.score,
            verified_against_context=True,
        )
        citations.append(cit)
        citation_by_id[cid] = cit

    edition_conflicts = _detect_edition_conflicts(selected_hits)
    return AssembledContext(
        hits=selected_hits,
        citations=citations,
        citation_by_id=citation_by_id,
        edition_conflicts=edition_conflicts,
        source_conflicts=_documents_that_disagree(selected_hits, citations),
        quarantined_injections=quarantined,
        total_chars=total_chars,
    )


# The account, customer or meter that a bill is about, as printed on it.
_SUBJECT_RE = re.compile(r"(?:account|customer|consumer|meter|হিসাব|গ্রাহক|মিটার)\s*(?:no|number|id|নং|নম্বর)[.\s:#]+((?=[a-z/-]*\d)[a-z0-9][a-z0-9/-]*)", re.I)


def _documents_that_disagree(hits: Sequence[RetrievalHit], citations: Sequence[ResolvedCitation]) -> List[Dict[str, Any]]:
    """Lines of different approved documents for the same period, facility and account that carry the same words and unit but
    another number. Two factories, or two meters, are expected to have different figures.
    Nothing is chosen between them: both values are shown. Numbers without a unit (bill or meter numbers) are left out."""
    stated: Dict[Tuple[Any, str], Dict[str, Tuple[str, str, ResolvedCitation]]] = {}
    for h, cit in zip(hits, citations):
        if h.namespace != "tenant_private" or not h.evidence_document_id:
            continue
        text = h.verbatim_text.translate(_BN_DIGITS)
        subject = (h.effective_date, h.facility_id, tuple(sorted({m.lower() for m in _SUBJECT_RE.findall(text)})))
        for line in text.splitlines():
            found = [m for m in _NUMBER_UNIT_RE.finditer(line) if m.group(2)]
            if len(found) != 1:
                continue
            m = found[0]
            unit = re.sub(r"\s+", "", m.group(2).lower())
            label = re.sub(r"[\s:.\-]+", " ", line[:m.start()] + line[m.end():]).strip().lower()
            if len(label) >= 4:
                value = m.group(1).replace(",", "").replace(" ", "")
                stated.setdefault((subject, f"{label} [{unit}]"), {}).setdefault(h.evidence_document_id, (value, m.group(0).strip(), cit))
    out = []
    for (_subject, label), by_document in stated.items():
        if len({value for value, *_ in by_document.values()}) > 1:
            out.append({"label": sanitize_untrusted_text(label.rsplit(" [", 1)[0])[0][:160],
                        "values": [{"value": shown, "citation_id": cit.citation_id, "source": cit.source}
                                   for _v, shown, cit in by_document.values()]})
    return out[:4]


def _detect_edition_conflicts(hits: Sequence[RetrievalHit]) -> List[str]:
    conflicts: List[str] = []
    combined = " ".join(h.verbatim_text for h in hits)
    if re.search(r"IPCC\s+1996", combined, re.I) and re.search(r"IPCC\s+2006", combined, re.I):
        conflicts.append("Edition transition detected: IPCC 1996 Guidelines vs IPCC 2006 Guidelines (sector allocation differs; verify period basis).")
    if re.search(r"\bAR5\b", combined) and re.search(r"\bAR6\b", combined):
        conflicts.append("GWP edition distinction detected: IPCC AR5 vs AR6 values present; confirm reporting period GWP basis (MIXED_GWP_BASIS forbidden).")
    if "0.550" in combined and ("UNVERIFIED" in combined or "SYNTHETIC" in combined):
        conflicts.append("Grid factor governance notice: historical 0.550 claim and agent-written Method A/B proposals are unverified/synthetic and require approved primary sources.")
    if re.search(r"\b1997\b", combined) and re.search(r"\bECR\s+2023\b", combined, re.I):
        conflicts.append("Regulatory supersession detected: ECR 2023 replaced legacy ECR 1997 categories.")

    namespaces = sorted({h.namespace for h in hits})
    if "official" in namespaces and "demo" in namespaces:
        conflicts.append("Mixed corpus notice: official verbatim passages and non-official demo summaries are both present and labeled separately.")
    return conflicts


def _unavailable_official_source(query: str, ctx: QueryContext, coverage: CorpusCoverageState) -> Optional[str]:
    """A request that names an official document still awaiting its PDF is unavailable, never backfilled."""
    if "official" not in ctx.allowed_namespaces or "demo" in ctx.allowed_namespaces:
        return None
    q_lower = normalize_for_search(sanitize_user_query(query)).lower()
    for missing_fname in coverage.official_missing_filenames:
        aliases = _MISSING_OFFICIAL_DOC_ALIASES.get(missing_fname, (missing_fname.lower(),))
        if missing_fname.lower() in q_lower or any(a in q_lower for a in aliases):
            from .corpus_governance import entry_for, load
            known = load()
            newer = next((d for d in known if d["id"] == (entry_for(missing_fname, known) or {}).get("superseded_by")), None)
            return (f"Unavailable official source: '{missing_fname}' is AWAITING_OWNER_PDF and is not indexed in the "
                    "official namespace. Demo summaries are not substituted."
                    + (f" It has also been replaced by: {newer['title']}, {newer['edition']}." if newer else ""))
    return None


def classify_evidence_sufficiency(
    query: str,
    hits: Sequence[RetrievalHit],
    ctx: QueryContext,
    coverage: CorpusCoverageState,
) -> Tuple[RefusalReason, Optional[str]]:
    """
    Distinguish unavailable official sources, ambiguous underspecified queries,
    absent evidence (low overlap/score), and answerable grounded evidence.
    """
    clean_q = sanitize_user_query(query)
    q_lower = normalize_for_search(clean_q).lower()

    # 1. Missing official manifest file requested when searching official scope
    if "official" in ctx.allowed_namespaces and "demo" not in ctx.allowed_namespaces:
        for missing_fname in coverage.official_missing_filenames:
            aliases = _MISSING_OFFICIAL_DOC_ALIASES.get(missing_fname, (missing_fname.lower(),))
            if missing_fname.lower() in q_lower or any(a in q_lower for a in aliases):
                return (
                    "unavailable_source",
                    f"Unavailable official source: '{missing_fname}' is AWAITING_OWNER_PDF and is not indexed in the official namespace. Demo summaries are not substituted.",
                )

    # 2. Ambiguous / underspecified short queries (e.g., "What is the emission factor?", "Which tier?", "ফ্যাক্টর কত?")
    raw_words = re.findall(r"[a-z0-9\u0980-\u09FF]+", clean_q.lower())
    q_toks = [w for w in raw_words if w not in {"what", "which", "is", "the", "a", "an", "of", "for", "কী", "কি", "কত", "কোন", "কোনটি"}]
    q_idents = extract_query_identifiers(clean_q)
    generic_only = {
        "emission", "emissions", "factor", "factors", "tier", "tiers", "report", "value", "number", "standard",
        "ফ্যাক্টর", "টিয়ার", "রিপোর্ট", "মান", "নির্গমন",
    }
    if len(q_toks) <= 2 and not q_idents and (not q_toks or all(t in generic_only for t in q_toks)):
        return (
            "ambiguous_question",
            "Ambiguous question: please specify the fuel, greenhouse gas, sector, standard/table reference, or reporting period.",
        )

    if not hits:
        return (
            "absent_evidence",
            "Insufficient authorized evidence: no matching passages were found in the allowed corpus namespaces.",
        )

    # 3. Concept-coverage + semantic sufficiency floor (prevents answering out-of-domain queries
    # that only share generic climate words like "CO2", "Bangladesh", "fuel", or "emission")
    from .bilingual_retrieval import BILINGUAL_DOMAIN_GLOSSARY, _strip_bn_suffix

    generic_bg = {
        "co2", "ghg", "carbon", "emission", "emissions", "factor", "factors", "fuel", "fuels",
        "energy", "bangladesh", "national", "policy", "standard", "year", "2025", "2026", "2030",
        "কার্বন", "নির্গমন", "জ্বালানি", "বাংলাদেশ", "বাংলাদেশের", "জাতীয়", "নীতি", "নীতিমালা",
    }
    raw_content = bilingual_tokenize(clean_q, expand_glossary=False)
    concept_groups: List[set[str]] = []
    specific_groups: List[set[str]] = []
    for raw_t in raw_content:
        stem_t = _strip_bn_suffix(raw_t)
        grp = {raw_t, stem_t}
        for k in (raw_t, stem_t):
            if k in BILINGUAL_DOMAIN_GLOSSARY:
                grp.update(BILINGUAL_DOMAIN_GLOSSARY[k])
        if len(grp) <= 2 and says_nothing(raw_t):
            continue
        concept_groups.append(grp)
        if not (grp <= generic_bg):
            specific_groups.append(grp)

    top_hit = hits[0]
    top_hay = normalize_for_search(top_hit.section_heading + "\n" + top_hit.verbatim_text).lower()
    top_doc_toks = set(bilingual_tokenize(top_hay, expand_glossary=False))

    total_matched = sum(1 for g in concept_groups if g & top_doc_toks)
    total_cov = total_matched / max(1, len(concept_groups))
    spec_matched = sum(1 for g in specific_groups if g & top_doc_toks)
    spec_cov = spec_matched / max(1, len(specific_groups)) if specific_groups else total_cov

    dense_sc = top_hit.dense_score if top_hit.dense_score is not None else 0.0
    sparse_sc = top_hit.sparse_score if top_hit.sparse_score is not None else 0.0

    # Out-of-domain / absent-evidence queries miss specific topic/entity concepts even when generic climate words overlap
    if specific_groups and spec_matched == 0:
        return (
            "absent_evidence",
            "Insufficient evidence in the authorized corpus to answer this question reliably.",
        )
    if specific_groups and spec_cov <= 0.28 and sparse_sc < 20.0 and dense_sc < 0.85:
        return (
            "absent_evidence",
            "Insufficient evidence in the authorized corpus to answer this question reliably.",
        )
    if specific_groups and spec_cov < 0.34 and sparse_sc < 12.0 and dense_sc < 0.87:
        return (
            "absent_evidence",
            "Insufficient evidence in the authorized corpus to answer this question reliably.",
        )
    if total_cov < 0.25 and sparse_sc < 18.0 and dense_sc < 0.86:
        return (
            "absent_evidence",
            "Insufficient evidence in the authorized corpus to answer this question reliably.",
        )
    return "none", None


def _extract_relevant_spans(query: str, hit: RetrievalHit, max_sentences: int = 2) -> List[str]:
    """Deterministically select the highest-overlap verbatim sentences/table lines from a cited chunk."""
    from .bilingual_retrieval import BILINGUAL_DOMAIN_GLOSSARY, _strip_bn_suffix

    sanitized, _ = sanitize_untrusted_text(hit.verbatim_text)
    for code in record_codes(query):  # it chose the document already; the other words say which line of it is asked
        query = query.replace(code, " ")
    q_toks = set(bilingual_tokenize(query, expand_glossary=True))
    q_idents = extract_query_identifiers(query)

    generic_header = {
        "table", "default", "emission", "factor", "factors", "fuel", "type", "english",
        "description", "lower", "upper", "ipcc", "2006", "guidelines", "stationary", "combustion",
        "net", "calorific", "value", "ncv", "carbon", "content", "co2", "ch4", "n2o", "kg", "tj", "gj", "gg",
    }
    entity_toks: set[str] = set()
    for raw_t in bilingual_tokenize(query, expand_glossary=False):
        st = _strip_bn_suffix(raw_t)
        grp = {raw_t, st}
        for k in (raw_t, st):
            if k in BILINGUAL_DOMAIN_GLOSSARY:
                grp.update(BILINGUAL_DOMAIN_GLOSSARY[k])
        for tok in grp:
            if tok not in generic_header and len(tok) >= 2:
                entity_toks.add(tok)

    raw_lines = [ln.strip() for ln in sanitized.splitlines() if len(ln.strip()) >= 8]
    candidates: List[str] = []
    # A page of prose is split into sentences even when it stands in a table (the definitions of Table 1.1): a line of it
    # ends where the paper ended. Rows of figures stay lines.
    figures = sum(1 for ln in raw_lines if len(re.findall(r"\d+(?:\.\d+)?", ln)) >= 2)
    if figures * 3 >= len(raw_lines) and (hit.is_table or len(raw_lines) >= 6):
        # Include paired adjacent lines for multi-line wrapped IPCC table cells (e.g. Table 2.11)
        candidates = list(raw_lines)
        for i in range(len(raw_lines) - 1):
            pair = f"{raw_lines[i]} {raw_lines[i + 1]}"
            if len(pair) <= 420:
                candidates.append(pair)
    else:
        joined = " ".join(raw_lines)
        candidates = [s.strip() for s in re.split(r"(?<=[.!?।])\s+", joined) if len(s.strip()) >= 12]
        if not candidates:
            candidates = raw_lines

    scored: List[Tuple[float, int, str]] = []
    for idx, cand in enumerate(candidates):
        c_norm = normalize_for_search(cand).lower()
        c_toks = set(bilingual_tokenize(c_norm, expand_glossary=False))
        ov = len(q_toks & c_toks)
        ent_ov = len(entity_toks & c_toks)
        id_hits = sum(2.0 for ident in q_idents if ident in c_norm)
        has_num = 1.5 if (hit.is_table and re.search(r"\d+(?:\.\d+)?", c_norm)) else 0.0
        # Penalize pure table column header rows when entity-specific data rows exist
        is_header_only = 1.0 if (hit.is_table and ent_ov == 0 and c_norm.startswith("table ")) else 0.0
        score = ov + (3.5 * ent_ov) + id_hits + has_num - (2.0 * is_header_only)
        if score > 0:
            scored.append((score, -idx, cand))

    if not scored:
        return [candidates[0][:380]] if candidates else [sanitized[:380]]

    scored.sort(reverse=True)
    limit = max_sentences + (1 if hit.is_table else 0)
    picked: List[str] = []
    for _, _, text in scored:
        if len(picked) >= limit:
            break
        clipped = text[:420] + ("..." if len(text) > 420 else "")
        label = next((i for i, existing in enumerate(picked) if existing in clipped and not re.search(r"\d", existing)), None)
        if label is not None and re.search(r"\d", clipped) and has_numeric_intent(query):
            picked[label] = clipped  # a label alone does not answer "how much"; its figure is on the next line
            continue
        if any(clipped in existing or existing in clipped for existing in picked):
            continue
        picked.append(clipped)
    return picked


def _extract_numbers_and_units(text: str) -> Tuple[List[str], List[str]]:
    nums: List[str] = []
    units: List[str] = []
    for m in _NUMBER_UNIT_RE.finditer(text):
        val = m.group(1).strip()
        unit = (m.group(2) or "").strip()
        if val and val not in nums:
            nums.append(val)
        if unit and unit not in units:
            units.append(unit)
    return nums[:8], units[:6]


def validate_citations_and_grounding(
    claims: Sequence[AnswerClaim],
    citations: Sequence[ResolvedCitation],
    authorized_hits: Sequence[RetrievalHit],
) -> Tuple[List[AnswerClaim], List[ResolvedCitation], List[str]]:
    """
    Server-side citation & numeric grounding validator (Gate F / Gate H).
    - Rejects any citation whose `(document_id, chunk_id, page)` is not present in `authorized_hits`.
    - Rejects any claim referencing a nonexistent or unverified citation ID.
    - Verifies numeric values in extractive claims appear verbatim in the cited span.
    Returns `(valid_claims, valid_citations, validation_warnings)`.
    """
    hit_lookup: Dict[Tuple[str, str, int], RetrievalHit] = {
        (h.document_id, h.chunk_id, h.page_number): h for h in authorized_hits
    }
    warnings: List[str] = []
    valid_citations: List[ResolvedCitation] = []
    valid_cid_map: Dict[str, Tuple[ResolvedCitation, RetrievalHit]] = {}

    for cit in citations:
        key = (cit.document_id, cit.chunk_id, cit.page)
        matched_hit = hit_lookup.get(key)
        if matched_hit is None:
            warnings.append(f"Rejected unverified citation '{cit.citation_id}' (document/chunk/page outside authorized context).")
            continue
        valid_citations.append(cit)
        valid_cid_map[cit.citation_id] = (cit, matched_hit)

    valid_claims: List[AnswerClaim] = []
    for cl in claims:
        if cl.entailment_method == "deterministic_tool_record":
            valid_claims.append(cl)
            continue
        if cl.entailment_method == "abstained":
            valid_claims.append(cl)
            continue
        kept_cids = [cid for cid in cl.citation_ids if cid in valid_cid_map]
        if not kept_cids:
            warnings.append(f"Dropped ungrounded claim '{cl.claim_id}' with no server-verified citations.")
            continue

        # Verify numerical tokens appear in the cited verbatim passage(s)
        cited_corpus = " ".join(
            normalize_for_search(valid_cid_map[cid][1].verbatim_text)
            for cid in kept_cids
        )
        missing_nums = [
            num for num in cl.numeric_values
            if normalize_for_search(num) not in cited_corpus and not any(
                prints(valid_cid_map[cid][1].verbatim_text, num) for cid in kept_cids)
        ]
        if missing_nums:
            warnings.append(f"Flagged numerical mismatch in '{cl.claim_id}': {missing_nums} not verbatim in cited span.")
            continue

        if kept_cids != cl.citation_ids:
            cl = cl.model_copy(update={"citation_ids": kept_cids})
        valid_claims.append(cl)

    return valid_claims, valid_citations, warnings


def synthesize_advisory_envelope(
    *,
    query: str,
    hits: Sequence[RetrievalHit],
    ctx: QueryContext,
    coverage: CorpusCoverageState,
    retrieval_method: str,
    tool_traces: Sequence[ToolExecutionTrace] = (),
    tool_claims: Sequence[AnswerClaim] = (),
    timing_ms: Optional[TimingBreakdownMs] = None,
    request_id: Optional[str] = None,
    forced_refusal: Optional[Tuple[RefusalReason, str]] = None,
    table_resolution: Optional[TableResolution] = None,
    support_hits: Sequence[RetrievalHit] = (),
    anchor_in_scope: Optional[Callable[[str], bool]] = None,
    check_names: bool = True,
    candidate_limit_reached: bool = False,
    refusal_details: Optional[Dict[str, Any]] = None,
) -> AdvisoryAnswerEnvelope:
    """
    Assemble bounded context, classify sufficiency, build deterministic extractive claims
    with server-resolved citations, and validate every citation & number server-side.

    Phase 04B-R: query anchors (entities, jurisdictions, editions, years) must appear in the evidence;
    numeric questions are answered only from a verified table cell (`table_resolution`), otherwise the
    response is a clarification, an explicit missing value, or clearly marked source excerpts.
    """
    t0 = time.perf_counter()
    req_id = request_id or f"req-{uuid.uuid4().hex[:12]}"

    limitations: List[str] = [
        "Advisory read-only response requiring human review; never modifies ledger records or certifies compliance.",
        "External LLM generation is disabled/unavailable in offline mode; answer uses deterministic extractive synthesis over verified retrieved spans.",
    ]
    if coverage.is_demo_only or (ctx.is_demo and "demo" in ctx.allowed_namespaces and "official" not in ctx.allowed_namespaces):
        limitations.append("DEMO SOURCES ONLY: grounded in synthetic/summary demo fixtures, not authoritative official regulatory PDFs.")
    elif not coverage.is_official_complete:
        limitations.append(coverage.coverage_notice)

    # 1. Pre-existing policy/security block
    if forced_refusal and forced_refusal[0] != "none":
        reason, msg = forced_refusal
        return AdvisoryAnswerEnvelope(
            request_id=req_id,
            answer=msg,
            claims=[
                AnswerClaim(
                    claim_id="CLM-1",
                    text=msg,
                    citation_ids=[],
                    grounded=True,
                    entailment_method="abstained",
                    limitation_note=f"Refusal reason: {reason}",
                )
            ],
            citations=[],
            insufficient_data=True,
            refusal_reason=reason,
            refusal_details=refusal_details or {},
            limitations=limitations,
            edition_conflicts=[],
            source_coverage=coverage,
            tool_traces=list(tool_traces),
            retrieval_method=retrieval_method,
            generation_mode="deterministic_extractive_fallback",
            external_llm_status="DISABLED_OR_UNAVAILABLE",
            timing_ms=timing_ms or TimingBreakdownMs(),
        )

    # 2. If deterministic read-only workspace tools produced authoritative records (even without doc hits)
    # Verified-cell support chunks come first so they always fit the bounded context and can be cited.
    support_ids = {h.chunk_id for h in support_hits}
    assembled = assemble_bounded_context(list(support_hits) + [h for h in hits if h.chunk_id not in support_ids])
    ctx_ms = (time.perf_counter() - t0) * 1000.0
    resolution_status = table_resolution.status if table_resolution is not None else "not_numeric"
    numeric_question = has_numeric_intent(query)
    checks: List[str] = []

    def _abstain(reason: RefusalReason, msg: str, numeric_status: Optional[str] = None, **details: Any) -> AdvisoryAnswerEnvelope:
        return AdvisoryAnswerEnvelope(
            request_id=req_id,
            answer=msg,
            claims=[AnswerClaim(claim_id="CLM-1", text=msg[:1200], citation_ids=[], grounded=True,
                                entailment_method="abstained", limitation_note=f"Refusal reason: {reason}")],
            citations=[],
            insufficient_data=True,
            refusal_reason=reason,
            refusal_details=details,
            candidate_limit_reached=candidate_limit_reached,
            limitations=limitations,
            edition_conflicts=assembled.edition_conflicts,
            source_conflicts=assembled.source_conflicts,
            source_coverage=coverage,
            tool_traces=list(tool_traces),
            retrieval_method=retrieval_method,
            generation_mode="deterministic_extractive_fallback",
            external_llm_status="DISABLED_OR_UNAVAILABLE",
            timing_ms=timing_ms or TimingBreakdownMs(context_assembly_ms=round(ctx_ms, 3)),
            numeric_status=numeric_status,  # type: ignore[arg-type]
            evidence_checks=checks,
        )

    if not tool_claims:
        unavailable = _unavailable_official_source(query, ctx, coverage)
        if unavailable:
            return _abstain("unavailable_source", unavailable)
        anchors = check_anchors(query if check_names else "", assembled.hits, anchor_in_scope)
        if anchors.anchors:
            checks.append("anchors_checked:" + ", ".join(anchors.anchors)[:200])
        if anchors.reason == "out_of_corpus":
            checks.append("anchors_absent_from_scope:" + ", ".join(anchors.missing_in_scope)[:200])
            return _abstain("out_of_corpus", (
                "Out of corpus: the authorized sources contain no reference to "
                f"{', '.join(anchors.missing_in_scope)}. No answer is given; ask about a covered standard, "
                "fuel or source, or check the source list."),
                code="NAME_NOT_IN_SOURCES", terms=list(anchors.missing_in_scope))
        if anchors.reason == "absent_evidence":
            checks.append("anchors_absent_from_evidence:" + ", ".join(anchors.missing_in_evidence)[:200])
            return _abstain("absent_evidence", (
                "Insufficient evidence: the retrieved passages do not mention "
                f"{', '.join(anchors.missing_in_evidence)}, so they cannot support an answer."),
                code="NAME_NOT_IN_PASSAGES", terms=list(anchors.missing_in_evidence))
        edition = absent_edition(query, assembled.hits) if check_names and numeric_question else None
        if edition:
            checks.append("edition_absent:" + edition)
            return _abstain("out_of_corpus", (
                f"Out of corpus: the authorized sources do not include the {edition} edition. Values of another edition are "
                "not given in its place."), code="EDITION_NOT_IN_SOURCES", terms=[edition])
        if resolution_status == "missing_value":
            cell = table_resolution.cells[0]
            checks.append(f"table_cell_missing:{cell.table_id}:p{cell.page}")
            return _abstain("missing_value", (
                f"{cell.table_id}{f' (p. {cell.page})' if cell.page else ''} lists '{cell.raw_value or 'blank'}' for "
                f"{cell.row_label} / {cell.column_header.split(' / ')[-1]}: the source gives no value, and none is inferred."),
                numeric_status="missing_value", code="CELL_WITHOUT_VALUE", table=cell.table_id, page=cell.page, row=cell.row_label,
                column=cell.column_header.split(" / ")[-1], printed=cell.raw_value)
        if resolution_status == "unresolved" and table_resolution.missing_entities:
            checks.append("table_row_absent:" + ", ".join(table_resolution.missing_entities)[:200])
            where = table_resolution.table.table_id if table_resolution.table else "the verified tables"
            return _abstain("out_of_corpus", (
                f"{where} in the authorized sources has no row for {', '.join(table_resolution.missing_entities)}. "
                "No value is given or inferred from neighbouring rows."),
                code="ROW_NOT_IN_TABLE", table=where, terms=list(table_resolution.missing_entities))
        if check_names and asks_how_much(query) and resolution_status in ("unresolved", "not_numeric") and not content_words(query):
            checks.append("nothing_named")
            return _abstain("ambiguous_question", (
                "Ambiguous question: it names a kind of value, but no fuel, technology or source. Please say which one, and the table "
                "if you know it."), numeric_status="ambiguous", code="NOTHING_NAMED")
        if resolution_status == "ambiguous":
            checks.append("table_lookup_ambiguous")
            options = "; ".join(table_resolution.candidates[:6])
            return _abstain("ambiguous_question", (
                "Ambiguous question: several source rows or tables match. Please name the table, sector, fuel or "
                f"technology. Candidates: {options}"), numeric_status="ambiguous",
                code="SEVERAL_ROWS_MATCH", options=table_resolution.candidates[:6])
        if resolution_status != "resolved":
            unknown = unknown_words(query, anchor_in_scope) if check_names else []
            if too_much_unknown(query, unknown, numeric_question and named_table(query) is not None):
                checks.append("words_absent_from_scope:" + ", ".join(unknown)[:200])
                return _abstain("out_of_corpus", (
                    f"Out of corpus: these words of the question occur in none of the authorized sources: {', '.join(unknown[:8])}. "
                    "No answer is given for the rest of the question alone."), code="WORDS_NOT_IN_SOURCES", terms=unknown[:8])
            if check_names and off_topic(query, assembled.hits):
                checks.append("no_passage_on_the_question")
                return _abstain("out_of_corpus", (
                    "Out of corpus: some words of the question occur in the authorized sources, but no passage is about the question "
                    "as a whole. No answer is put together from separate passages."), code="NO_PASSAGE_ON_QUESTION")
            refusal_reason, refusal_msg = classify_evidence_sufficiency(query, assembled.hits, ctx, coverage)
            if refusal_reason != "none":
                return _abstain(refusal_reason, refusal_msg or "Insufficient authorized evidence to answer this question.")

    # 3. Build atomic claims: verified table cells for resolved numeric questions, otherwise extractive spans
    t_gen0 = time.perf_counter()
    raw_claims: List[AnswerClaim] = list(tool_claims)
    numeric_status: Optional[str] = None
    if resolution_status == "resolved" and not tool_claims:
        raw_claims.extend(_cell_claims(table_resolution.cells, assembled, start=len(raw_claims)))
        if any(c.entailment_method == "verified_table_cell" for c in raw_claims):
            numeric_status = "resolved_cell"
            checks.append(f"table_cell_verified:{TABLE_EXTRACTION_VERSION}")
            limitations.append(
                "Numbers are quoted from the verified source table cell shown; nothing was converted or computed. "
                "Approve any factor through Emission Factor governance before ledger use."
            )
    if numeric_status is None:
        if numeric_question and not tool_claims:
            numeric_status = "source_only_unresolved"
            checks.append("table_lookup_unresolved:" + (table_resolution.reason if table_resolution else "no verified table"))
            limitations.append(
                "Source excerpts only: the requested number was not resolved to a single verified table cell. "
                "Read the cited row in the source before using any value."
            )
        for idx, hit in enumerate(assembled.hits[:3]):
            cit = assembled.citations[idx]
            spans = _extract_relevant_spans(query, hit, max_sentences=1 if idx > 0 else 2)
            for sp in spans:
                if len(raw_claims) >= 5:
                    break
                nums, units = _extract_numbers_and_units(sp)
                note = "Demo summary excerpt (not official gazette/standard text)." if hit.namespace == "demo" else None
                if numeric_status == "source_only_unresolved":
                    note = "Source excerpt only; numbers here are not a resolved answer."
                raw_claims.append(
                    AnswerClaim(
                        claim_id=f"CLM-{len(raw_claims) + 1}",
                        text=f"[{cit.citation_id}] {sp}",
                        citation_ids=[cit.citation_id],
                        numeric_values=nums,
                        units=units,
                        grounded=True,
                        entailment_method="verbatim_extractive_span",
                        limitation_note=note,
                    )
                )
    gen_ms = (time.perf_counter() - t_gen0) * 1000.0

    # 4. Server-side citation & grounding verification
    t_val0 = time.perf_counter()
    valid_claims, valid_citations, val_warnings = validate_citations_and_grounding(
        raw_claims, assembled.citations, assembled.hits
    )
    val_ms = (time.perf_counter() - t_val0) * 1000.0
    if assembled.quarantined_injections > 0:
        limitations.append(
            f"Security notice: quarantined {assembled.quarantined_injections} untrusted directive pattern(s) inside retrieved text."
        )
    limitations.extend(val_warnings)
    if numeric_status == "resolved_cell" and not any(c.entailment_method == "verified_table_cell" for c in valid_claims):
        numeric_status = None  # a cell claim that fails citation validation is never shown

    if not valid_claims:
        msg = "Insufficient verified evidence after server-side citation grounding validation."
        return AdvisoryAnswerEnvelope(
            request_id=req_id,
            answer=msg,
            claims=[],
            citations=[],
            insufficient_data=True,
            refusal_reason="absent_evidence",
            limitations=limitations,
            edition_conflicts=assembled.edition_conflicts,
            source_conflicts=assembled.source_conflicts,
            source_coverage=coverage,
            tool_traces=list(tool_traces),
            retrieval_method=retrieval_method,
            generation_mode="deterministic_extractive_fallback",
            external_llm_status="DISABLED_OR_UNAVAILABLE",
            timing_ms=timing_ms or TimingBreakdownMs(
                context_assembly_ms=round(ctx_ms, 3),
                generation_ms=round(gen_ms, 3),
                validation_ms=round(val_ms, 3),
            ),
            evidence_checks=checks,
        )

    lines = [cl.text for cl in valid_claims]
    if assembled.edition_conflicts:
        lines.append("Edition/source notes: " + " ".join(assembled.edition_conflicts))
    for c in assembled.source_conflicts:
        lines.append(f"Your documents disagree on '{c['label']}': " + "; ".join(f"{v['value']} [{v['citation_id']}]" for v in c["values"])
                     + ". No value is chosen; check the documents.")
    answer_text = "\n".join(lines)

    base_timing = timing_ms or TimingBreakdownMs()
    final_timing = base_timing.model_copy(
        update={
            "context_assembly_ms": round(ctx_ms, 3),
            "generation_ms": round(gen_ms, 3),
            "validation_ms": round(val_ms, 3),
            "total_ms": round(base_timing.retrieval_ms + base_timing.rerank_ms + base_timing.tools_ms + ctx_ms + gen_ms + val_ms, 3),
        }
    )

    return AdvisoryAnswerEnvelope(
        request_id=req_id,
        answer=answer_text,
        claims=valid_claims,
        citations=valid_citations,
        insufficient_data=False,
        refusal_reason="none",
        candidate_limit_reached=candidate_limit_reached,
        limitations=limitations,
        edition_conflicts=assembled.edition_conflicts,
            source_conflicts=assembled.source_conflicts,
        source_coverage=coverage,
        tool_traces=list(tool_traces),
        retrieval_method=retrieval_method,
        generation_mode="deterministic_extractive_fallback",
        external_llm_status="DISABLED_OR_UNAVAILABLE",
        timing_ms=final_timing,
        numeric_status=numeric_status,  # type: ignore[arg-type]
        evidence_checks=checks,
    )


def _cell_claims(cells: Sequence[TableCell], assembled: AssembledContext, *, start: int) -> List[AnswerClaim]:
    """One claim per verified cell, cited to an authorized chunk on the same page that shows the row and value."""
    claims: List[AnswerClaim] = []
    for cell in cells:
        cit = _citation_for_cell(cell, assembled)
        if cit is None:
            continue  # never assert a cell we cannot point to in the authorized context
        evidence = TableCellEvidence(
            table_id=cell.table_id[:160],
            source_id=cell.source_id,
            file_sha256=cell.file_sha256 if re.fullmatch(r"[0-9a-fA-F]{64}", cell.file_sha256 or "") else None,
            page=cell.page,
            row_group=cell.row_group[:240],
            row_label=cell.row_label[:240],
            column_header=(cell.column_header or "value")[:300],
            raw_value=cell.raw_value[:60],
            value_kind="point" if cell.kind == "point" else "range",
            decimal_value=str(cell.value) if cell.value is not None else None,
            unit=cell.unit or "",
            qualifier=cell.qualifier,  # type: ignore[arg-type]
            bbox=list(cell.bbox) if cell.bbox else None,
            extraction_method=TABLE_EXTRACTION_VERSION if not cell.demo else "markdown_pipe_table/04br.1",
            demo=cell.demo,
        )
        claims.append(AnswerClaim(
            claim_id=f"CLM-{start + len(claims) + 1}",
            text=f"[{cit.citation_id}] {describe_cell(cell)}",
            citation_ids=[cit.citation_id],
            numeric_values=[cell.raw_value],
            units=[cell.unit] if cell.unit else [],
            grounded=True,
            entailment_method="verified_table_cell",
            table_cell=evidence,
            limitation_note=("DEMO fixture value, not an authoritative factor." if cell.demo
                             else "Quoted verbatim from the source table cell; review before use."),
        ))
    return claims


def prints(text: str, value: str) -> bool:
    """The value stands in the passage as a number of its own: "107 000" in "1 107 000 95 700", but "10" not in "110"."""
    squeeze = lambda t: re.sub(r"[\u2010-\u2015\u2212]", "-", t.translate(_BN_DIGITS))
    parts = [re.escape(p) for p in re.split(r"[\s,]+", squeeze(value).strip()) if p]
    return bool(parts) and re.search(r"(?<![\d.])" + r"[\s,]*".join(parts) + r"(?![\d]|\.\d)", squeeze(text)) is not None


def row_words(label: str) -> List[str]:
    return [w for w in re.findall(r"[a-z0-9]+", label.lower()) if len(w) > 1][:6]


def _citation_for_cell(cell: TableCell, assembled: AssembledContext) -> Optional[ResolvedCitation]:
    words = row_words(cell.row_label)
    for hit, cit in zip(assembled.hits, assembled.citations):
        if hit.source_id != cell.source_id:
            continue
        if cell.page is not None and hit.page_number != cell.page:
            continue
        if cell.demo and not cell.table_id.endswith(hit.section_heading):
            continue
        text = normalize_for_search(hit.verbatim_text).lower()
        if prints(hit.verbatim_text, cell.raw_value) and all(w in text for w in words):
            return cit
    return None
