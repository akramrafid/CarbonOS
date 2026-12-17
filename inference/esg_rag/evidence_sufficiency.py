"""
Phase 04B-R Gate C: entity, jurisdiction, edition and time anchoring for evidence sufficiency.

The 04B abstention gate measured lexical concept coverage, so generic domain words ("aviation", "fuel",
"emission", "limit") let unrelated IPCC passages answer questions about ReFuelEU or a 2035 seabed rule.
Here a question's *anchors* must appear in the retrieved evidence:

- years (19xx/20xx, Bengali numerals normalised), e.g. a "2045 mandate" or the "2019 Refinement";
- acronyms and proper names written in Latin script (CBAM, MARPOL, AR7, FY2025, Vietnam, Streamlined ...);
- inside Bangla questions, every Latin-script term (users write standard and fuel names in English);
- Bangla jurisdiction and institution names through a small bilingual gazetteer.

Units, question words and generic table words are not anchors. A missing anchor that occurs nowhere in the
caller's authorized scope is `out_of_corpus`; one that exists in scope but not in the retrieved passages is
insufficient evidence (`absent_evidence`). Valid paraphrases are not required to match exactly: only anchor
terms are checked, word by word, case-insensitively, with plural tolerance.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional, Sequence, Tuple

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_BN_CHARS = re.compile(r"[ঀ-৿]")
_YEAR_RE = re.compile(r"(?<![\d.])((?:19|20)\d{2})(?![\d.])")
_LATIN_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:['’][A-Za-z]+)?")
_UNIT_ATOMS = {"kg", "tj", "gj", "gg", "mwh", "kwh", "gwh", "mw", "kw", "t", "tco2", "tco2e", "co2e", "m3", "tonne",
               "tonnes", "ton", "tons", "pct", "percent", "hr", "mt"}
_STOP = {
    "what", "which", "who", "whom", "how", "when", "where", "why", "is", "are", "was", "were", "does", "do", "did",
    "the", "a", "an", "in", "on", "of", "for", "to", "by", "from", "under", "according", "give", "list", "and", "or",
    "with", "its", "it", "per", "at", "as", "that", "this", "these", "those", "be", "can", "will", "default", "value",
    "values", "table", "section", "chapter", "page", "note", "lower", "upper", "average", "minimum", "maximum",
}
# Bangla names of jurisdictions/institutions -> the Latin anchor that evidence must contain.
_BN_GAZETTEER: Tuple[Tuple[str, str], ...] = (
    ("ভারত", "India"), ("পাকিস্তান", "Pakistan"), ("শ্রীলঙ্কা", "Sri Lanka"), ("চীন", "China"),
    ("ভিয়েতনাম", "Vietnam"), ("নেপাল", "Nepal"), ("মিয়ানমার", "Myanmar"), ("জাপান", "Japan"),
    ("যুক্তরাজ্য", "UK"), ("যুক্তরাষ্ট্র", "USA"), ("ইউরোপীয় ইউনিয়ন", "EU"), ("ইইউ", "EU"),
    ("বাংলাদেশ ব্যাংক", "Bangladesh Bank"), ("বিশ্বব্যাংক", "World Bank"), ("জাতিসংঘ", "United Nations"),
)


# Words about the assistant itself, not about the corpus ("when the external LLM provider is offline").
_SYSTEM_VOCAB = {"llm", "ai", "gpt", "api", "provider", "model", "copilot", "carbonos", "chatbot"}
_EN_JURISDICTIONS = {
    "eu", "uk", "us", "usa", "india", "pakistan", "china", "vietnam", "nepal", "myanmar", "japan", "indonesia",
    "sri", "lanka", "germany", "france", "brazil", "australia", "canada", "korea", "singapore", "thailand",
}
# Chemical formulas extracted from PDFs often split their subscripts: "CH 4", "N 2O", "CO 2".
_FORMULA_SPLIT_RE = re.compile(r"\b(co|ch|n|so|sf|nh|hfc|h)\s+(\d)(o)?\b")


@dataclass(frozen=True)
class AnchorCheck:
    anchors: Tuple[str, ...]
    missing_in_evidence: Tuple[str, ...]
    missing_in_scope: Tuple[str, ...]
    hard_missing: Tuple[str, ...] = ()
    soft_missing_ratio: float = 0.0

    @property
    def reason(self) -> Optional[str]:
        """Hard anchors (years, identifiers, jurisdictions, unknown acronyms) decide alone; other names need a majority."""
        if not self.hard_missing and not (self.soft_missing_ratio >= 0.5 and len(self.missing_in_evidence) >= 2):
            return None
        if any(a in self.missing_in_scope for a in (self.hard_missing or self.missing_in_evidence)):
            return "out_of_corpus"
        return "absent_evidence"


def normalize(text: str) -> str:
    t = (text or "").translate(_BN_DIGITS).lower()
    t = re.sub(r"[‐-―−]", "-", t)
    t = _FORMULA_SPLIT_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(3) or ''}", t)
    return re.sub(r"\s+", " ", t)


def _kind(anchor: str) -> str:
    if _YEAR_RE.fullmatch(anchor):
        return "year"
    if anchor.lower() in _EN_JURISDICTIONS or anchor in {en for _, en in _BN_GAZETTEER}:
        return "jurisdiction"
    if any(c.isdigit() for c in anchor):
        return "identifier"
    if len(anchor) >= 3 and anchor.isupper():
        return "acronym"
    return "name"


def _is_unit(token: str) -> bool:
    parts = re.split(r"[/]", token.lower())
    return all(p in _UNIT_ATOMS or re.fullmatch(r"\d+", p or "0") for p in parts)


def query_anchors(query: str) -> List[str]:
    """Anchor terms the evidence must contain (deduplicated, in query order)."""
    q = (query or "").translate(_BN_DIGITS)
    is_bangla = bool(_BN_CHARS.search(q))
    anchors: List[str] = []

    def add(term: str) -> None:
        if term and term.lower() not in {a.lower() for a in anchors}:
            anchors.append(term)

    for m in _YEAR_RE.finditer(q):
        add(m.group(1))
    # Latin tokens; slash/hyphen compounds are matched as separate words ("Bituminous/Sub-bituminous").
    words = list(_LATIN_TOKEN_RE.finditer(q))
    for idx, m in enumerate(words):
        token = re.sub(r"['’]s$", "", m.group(0))
        low = token.lower()
        if low in _STOP or low in _SYSTEM_VOCAB or _is_unit(token) or len(token) < 2:
            continue
        if m.start() > 0 and q[m.start() - 1].isdigit():
            continue  # fragment of a code such as "1A2b"; identifiers are matched by the retriever, not here
        if re.fullmatch(r"(?:co|ch|n|so|sf|nh)\d+o?", low):
            continue  # gas formulas are scope vocabulary, not entities
        upper_count = sum(1 for c in token if c.isupper())
        is_acronym = upper_count >= 2 or (upper_count >= 1 and any(c.isdigit() for c in token))
        sentence_start = idx == 0 or q[max(0, m.start() - 2):m.start()].strip() in {".", "?", "!"}
        is_proper = token[0].isupper() and not sentence_start
        if is_acronym or is_proper or (is_bangla and len(token) >= 3):
            add(token)
    for bn, en in _BN_GAZETTEER:
        if bn in q:
            add(en)
    return anchors


def _present(anchor: str, haystack: str, raw_haystack: str = "") -> bool:
    if anchor.isupper() and len(anchor) >= 2 and anchor.isalpha() and raw_haystack:
        # acronyms are case-specific: "FAR" is not the word "far", "EU" is not "eu" inside a word
        return re.search(r"(?<![A-Za-z0-9])" + re.escape(anchor) + r"s?(?![A-Za-z])", raw_haystack) is not None
    a = normalize(anchor)
    stem = a[:-1] if a.endswith("s") and len(a) > 3 else a
    # plural tolerant; a trailing footnote marker ("Pits4", "Combustor2") still counts as the word
    pattern = r"(?<![a-z0-9])" + re.escape(stem) + r"(?:s|es)?(?:\d{1,2})?(?![a-z0-9])"
    return re.search(pattern, haystack) is not None


def evidence_haystack(hits: Iterable[object]) -> Tuple[str, str]:
    parts = []
    for h in hits:
        for attr in ("section_heading", "verbatim_text", "edition", "filename", "jurisdiction"):
            parts.append(str(getattr(h, attr, "") or ""))
    raw = " \n ".join(parts)
    return normalize(raw), raw


def check_anchors(query: str, hits: Sequence[object], in_scope: Optional[Callable[[str], bool]] = None) -> AnchorCheck:
    anchors = query_anchors(query)
    hay, raw = evidence_haystack(hits)
    missing = [a for a in anchors if not _present(a, hay, raw)]
    out_of_scope = [a for a in missing if in_scope is not None and not in_scope(a)]
    hard = [a for a in missing if _kind(a) in ("year", "identifier", "jurisdiction")
            or (_kind(a) == "acronym" and a in out_of_scope)]
    soft = [a for a in anchors if _kind(a) in ("name", "acronym")]
    soft_missing = [a for a in soft if a in missing]
    ratio = len(soft_missing) / len(soft) if soft else 0.0
    return AnchorCheck(tuple(anchors), tuple(missing), tuple(out_of_scope), tuple(hard), ratio)


def scope_lookup(texts: Iterable[str]) -> Callable[[str], bool]:
    """Build an anchor-presence lookup over the caller's authorized scope (one request scope at a time)."""
    raw = " \n ".join(texts)
    blob = normalize(raw)
    return lambda anchor: _present(anchor, blob, raw)
