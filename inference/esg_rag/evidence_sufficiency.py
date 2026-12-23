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


# Everyday Bangla of a question: words that say how something is asked, not what it is about. Stems; endings are removed first.
_BN_EVERYDAY = set("""
উৎস খাত উপখাত কার্যকর ব্যবহার ব্যবহৃত ব্যবধান অন্তর্ভুক্ত গণনা অন্যান্য অন্য ব্যবস্থা বছর সাল মাস দিন দেওয়া দেয় দেখাও করতে হবে হতে কোনো নিম্ন উচ্চ
সর্বনিম্ন সর্বোচ্চ ন্যূনতম পরিসর বোঝা বোঝায় কাজ উন্নত অনুন্নত সবচেয়ে বলা বলে বলতে অধীন রিপোর্ট প্রতিবেদন তালিকা তালিকাভুক্ত দুটি নির্দেশ
নির্দেশিকা নিশ্চিত বাধ্যতামূলক নির্ধারিত ভিত্তিক ভিত্তি বনাম মোট বড় ছোট শতাংশ স্তর অংশ মধ্য মধ্যে প্রাথমিক কঠিন তরল মূলত মূল প্রধান প্রধানত কাকে
বিভাগ প্রয়োজন উপযুক্ত সংজ্ঞায়িত সম্পর্কে অনুশীলন ভালো আলাদা পরীক্ষা ধরন কী ক্ষেত্র প্রযোজ্য শর্ত বাদ তুলনা পেতে পাওয়া যায় যাবে রেফারেন্স
প্যারামিটার হিসেবে বিকল্প থাকলে থাকা না নেই শেষ ঘটে ভিন্ন ওপর উপর নির্ভর কথা নিয়ে নিয়ম অসুবিধা বাস্তব এক একই দেশ জাতীয় বেশি কম গড় সংগ্রহ কারণ কারণে
আগে পরে নোট বৈশিষ্ট্য ভূমিকা নাম তারিখ ভাগ বিভক্ত প্রক্রিয়া প্রতি টন ইউনিট পরিমাণ সীমা মাত্রা হার কে কার কাদের কবে কতজন কতটি আমাদের আমার আপনি তা তার
তাদের কোথা কীসের কেমন ধরনের বোঝানো উল্লেখ উল্লিখিত অনুসারে মতে দরকার নির্বাচন যাচাই তৈরি রাখা লেখা জন্যে সাথে সঙ্গে প্রকার নিয়মিত কারখানা
অঞ্চল দায়িত্ব শক্তি অগ্রাধিকার জারি হালনাগাদ ছিল আছে করুন করেছে পেয়েছে হয় হলে পালন উদ্ভূত মধ্যবর্তী দৃঢ়ভাবে টাকা
ডেমো টেবিলে সারণিতে তে এ কোন কিলোমিটার কনফিগারেশন ব্যবস্থার হিসাবে গ্রেড এনার্জি ইন্ডাস্ট্রিজ সেক্টর
""".split())
_EN_EVERYDAY = set("""about also because been before being both could each else have here into know like mean means more most must need
only other over please same some such than them then there they those through tell show find explain describe define defined definition called
known said says footnote footnotes cited want were your ours much many long often another between during after against within without should would state stated states
""".split())
# Acronyms whose sources write the words in lower case.
_ACRONYMS = {"ECC": ("environmental clearance",), "EAC": ("energy attribute certificate",), "PPA": ("power purchase agreement",),
             "GWP": ("global warming potential",), "NCV": ("net calorific value",), "EF": ("emission factor",)}
_BN_WORD = re.compile(r"[ঀ-৿]+[0-9]*")


def says_nothing(token: str) -> bool:
    """An everyday Bangla word, which an English passage cannot be expected to contain."""
    from .bilingual_retrieval import _BN_STOPWORDS, _strip_bn_suffix
    from .corpus_ingestion import normalize_for_search
    known = {normalize_for_search(w) for w in (*_BN_EVERYDAY, *_BN_STOPWORDS)}
    return bool({token, _strip_bn_suffix(token)} & known)


def _without_explained_names(q: str) -> str:
    """The question without Bangla names that stand directly before their Latin form in brackets."""
    for m in list(re.finditer(r"\(\s*[A-Za-z][^)]*\)", q)):
        for w in list(_BN_WORD.finditer(q[:m.start()]))[-len(m.group(0).split()) - 1:]:
            q = q[:w.start()] + " " * (w.end() - w.start()) + q[w.end():]
    return q


def unknown_words(query: str, in_scope: Optional[Callable[[str], bool]] = None) -> List[str]:
    """Bangla words that no source can be checked for: not everyday, not in the glossary, and in none of the caller's
    passages. The sources are mostly English, so without this a question about something else looked answered because the
    rest of it ("factor", "table 1.4") matched. A Bangla name directly before its Latin form in brackets is explained by it."""
    from .bilingual_retrieval import BILINGUAL_DOMAIN_GLOSSARY, _BN_STOPWORDS, _strip_bn_suffix
    from .corpus_ingestion import normalize_for_search

    q = _without_explained_names(normalize_for_search(query))
    if not _BN_CHARS.search(q):  # an English question: words that occur nowhere in the caller's sources
        from .table_cells import _QUESTION_VOCAB
        words = dict.fromkeys(w for w in re.findall(r"[a-z][a-z-]{3,}", q.lower()) if w not in _QUESTION_VOCAB | _STOP | _EN_EVERYDAY)
        return [w for w in words if in_scope is not None and not in_scope(w) and not (w.endswith("ed") and in_scope(w[:-1]))]
    known = {normalize_for_search(w) for w in (*_BN_EVERYDAY, *_BN_STOPWORDS)}
    known |= {normalize_for_search(part) for key in BILINGUAL_DOMAIN_GLOSSARY for part in re.split(r"[ -]", key)}
    gazetteer = " ".join(normalize_for_search(bn) for bn, _ in _BN_GAZETTEER)
    out: List[str] = []
    for m in _BN_WORD.finditer(q):
        word = m.group(0)
        forms = {word, _strip_bn_suffix(word), _strip_bn_suffix(_strip_bn_suffix(word))}
        forms |= {f[: -len("ভিত্তিক")] for f in forms if f.endswith("ভিত্তিক")} | {f[:-3] + "ৎ" for f in forms if f.endswith("তের")}
        forms |= {f[:-1] for f in forms if f.endswith("র") and len(f) > 3} | {f + "র" for f in forms}
        if len(word) < 3 or forms & known or any(f in gazetteer for f in forms if len(f) > 3):
            continue
        if in_scope is not None and any(in_scope(f) for f in forms if len(f) >= 3):
            continue
        if word not in out:
            out.append(word)
    return out


def content_words(query: str) -> List[Tuple[str, frozenset]]:
    """What a question is about: its words without everyday ones and without the words for a value ("default emission factor"),
    each with the forms and English terms it can have in a source."""
    from .bilingual_retrieval import BILINGUAL_DOMAIN_GLOSSARY, _strip_bn_suffix
    from .corpus_ingestion import normalize_for_search
    from .table_cells import _QUESTION_VOCAB
    general = _STOP | _EN_EVERYDAY | _QUESTION_VOCAB
    out = []
    text = _without_explained_names(normalize_for_search(query)).lower()
    for word in dict.fromkeys(re.findall(r"[ঀ-৿]+|[a-z][a-z0-9]*", text)):
        stem = _strip_bn_suffix(word)
        terms = {*BILINGUAL_DOMAIN_GLOSSARY.get(word, ()), *BILINGUAL_DOMAIN_GLOSSARY.get(stem, ())}
        if len(word) < 3 or word in general or _is_unit(word) or says_nothing(word) or (terms and terms <= general):
            continue
        out.append((word, frozenset({word, stem, *terms})))
    return out


_MONEY = re.compile(r"\b(?:pric|cost|cheap|expensive|buy|purchas|salar|wage)|(?<![ঀ-৿])(?:দাম|মূল্য(?!া)|খরচ|কেনা|কিনব|বেতন|মজুরি)", re.I)
_AMOUNT = re.compile(r"\b(?:taka|tk|bdt|usd|total amount|amount payable)\b|৳|টাকা", re.I)  # a bill states these


def off_topic(query: str, hits: Sequence[object]) -> bool:
    """No single passage holds half of what the question is about. "Which energy company's stock should we buy to hedge fuel
    prices" finds stock in one passage and prices in another; together they are still no answer. A Bangla word without an
    English term cannot be found in an English source; `unknown_words` judges those. When a price, a cost or what to buy is
    asked, only a passage that speaks of money counts: "what does natural gas cost" is no question about natural gas."""
    from .bilingual_retrieval import bilingual_tokenize
    from .corpus_ingestion import normalize_for_search
    money = _MONEY.search(normalize_for_search(query))
    asked = [(w, forms) for w, forms in content_words(query) if any(re.match(r"[a-z]", f) for f in forms)]
    if not (asked or money) or not hits:
        return False
    if money:
        hits = [h for h in hits if _MONEY.search(evidence_haystack([h])[1]) or _AMOUNT.search(evidence_haystack([h])[1])]
        if not hits:
            return True
    best = 0
    for h in hits:
        words = set(bilingual_tokenize(evidence_haystack([h])[1], expand_glossary=False))
        words |= {w[:-1] for w in words if w.endswith("s")} | {f"{w}s" for w in words}
        best = max(best, sum(1 for _, forms in asked if forms & words))
    return best * 2 < len(asked)


def too_much_unknown(query: str, unknown: Sequence[str], names_a_table: bool) -> bool:
    """One unknown word is enough when a value of a named table is asked and no cell answers it: the word is the row. Any
    other question is refused when at least two words, and a third of what it says, are unknown."""
    content = [w for w in re.findall(r"[A-Za-z]{4,}|[ঀ-৿]{3,}", query)]
    return bool(unknown) if names_a_table else len(unknown) >= 2 and len(unknown) * 3 >= len(content)


_EDITION_WORDS = re.compile(r"guideline|edition|version|revised|refinement|supplement|নির্দেশিকা|সংস্করণ|রিফাইনমেন্ট|সংশোধিত", re.I)
_COMPARES = re.compile(r"\b(?:since|relative|chang\w*|compar\w*|differ\w*|new|than|versus|vs)\b|তুলনা|পরিবর্তন|পার্থক্য|থেকে", re.I)


def absent_edition(query: str, hits: Sequence[object]) -> Optional[str]:
    """The edition year of a value question when no retrieved source is of that edition. A 2006 text that mentions the 1996
    Guidelines does not hold the 1996 values."""
    q = (query or "").translate(_BN_DIGITS)
    if _COMPARES.search(q):
        return None
    for m in _YEAR_RE.finditer(q):
        near = q[max(0, m.start() - 45): m.end() + 45]
        if _EDITION_WORDS.search(near) and not any(m.group(1) in f"{getattr(h, 'edition', '')} {getattr(h, 'filename', '')}" for h in hits):
            return m.group(1)
    return None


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


_CODE_RE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9]+(?:[-/][A-Za-z0-9]+)*(?![A-Za-z0-9])")
_NOT_A_CODE = re.compile(r"(?:hfc|pfc|hcfc|cfc|hfo|hfe|r|fy)[-\d].*|\d{1,4}([-/])\d{1,2}(?:\1\d{1,4})?", re.I)  # gases, financial years, dates


def record_codes(query: str) -> List[str]:
    """Numbers that name one bill, account or meter (DEMO-E-2202-2606, 7700-2202, RI202506558): at least three digits beside
    a year and a letter, or seven digits with a hyphen. A plain number is a value, 100-200 a range and a year a year."""
    out = []
    for m in _CODE_RE.finditer((query or "").translate(_BN_DIGITS)):
        code = m.group(0)
        digits = sum(c.isdigit() for c in re.sub(r"(?<!\d)(?:19|20)\d\d(?!\d)", "", code))
        if digits >= (3 if re.search("[A-Za-z]", code) else 7) and not code.isdigit() and not _NOT_A_CODE.fullmatch(code) and not _is_unit(code) and not re.fullmatch(r"\d+[A-Za-z]{1,4}\d?", code):
            out.append(code)
    return out


def has_code(text: str, code: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + re.sub(r"\\?[-/]", "[-/ ]?", re.escape(normalize(code))) + r"(?![a-z0-9])", normalize(text)) is not None


def query_anchors(query: str) -> List[str]:
    """Anchor terms the evidence must contain (deduplicated, in query order)."""
    q = (query or "").translate(_BN_DIGITS)
    is_bangla = bool(_BN_CHARS.search(q))
    anchors: List[str] = []

    def add(term: str) -> None:
        if term and term.lower() not in {a.lower() for a in anchors}:
            anchors.append(term)

    for code in record_codes(q):
        add(code)
        q = q.replace(code, " " * len(code))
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
        if re.search(r"(?<![A-Za-z0-9])" + re.escape(anchor) + r"s?(?![A-Za-z])", raw_haystack):
            return True
        # ECC is there when "Environmental Clearance Certificate" is
        spelled = r"[ -]".join(rf"{c}[a-z]{{3,}}" for c in anchor)
        return len(anchor) >= 3 and (re.search(rf"\b{spelled}", raw_haystack) is not None
                                     or any(phrase in haystack for phrase in _ACRONYMS.get(anchor, ())))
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
    for m in re.finditer(r"[A-Z][a-z]+(?: [A-Z][a-z]+){2,4}", query or ""):  # "High Speed Diesel" is there when HSD is
        if _present("".join(w[0] for w in m.group(0).split()), hay, raw):
            missing = [a for a in missing if a not in m.group(0).split()]
    out_of_scope = [a for a in missing if in_scope is not None and not in_scope(a)]
    from .table_cells import has_numeric_intent, named_table
    value_asked = has_numeric_intent(query) and named_table(query) is None  # a figure of a named report or gas must come from a passage that names it
    hard = [a for a in missing if _kind(a) in ("year", "identifier", "jurisdiction")
            or (_kind(a) == "acronym" and (value_asked or a in out_of_scope))]
    soft = [a for a in anchors if _kind(a) in ("name", "acronym")]
    soft_missing = [a for a in soft if a in missing]
    ratio = len(soft_missing) / len(soft) if soft else 0.0
    return AnchorCheck(tuple(anchors), tuple(missing), tuple(out_of_scope), tuple(hard), ratio)


def scope_lookup(texts: Iterable[str]) -> Callable[[str], bool]:
    """Build an anchor-presence lookup over the caller's authorized scope (one request scope at a time)."""
    raw = " \n ".join(texts)
    blob = normalize(raw)
    return lambda anchor: _present(anchor, blob, raw)
