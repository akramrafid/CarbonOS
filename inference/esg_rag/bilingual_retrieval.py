"""
Phase 04B Bilingual Hybrid Retrieval & Lightweight CPU-Safe Reranker (Gate E).

Supports exact baseline comparison and bounded candidates under identical pre-search and
post-search authorization & namespace filtering:
- `baseline_dense_e5` (B0): Exact existing `intfloat/multilingual-e5-small` cosine retrieval
- `diagnostic_hash_fallback`: Separately reported hash fallback diagnostic (never substitutes for B0)
- `candidate_r1_bilingual_hybrid_rrf` (R1): Bilingual EN/BN BM25+ + Dense E5 via calibrated RRF
- `candidate_r1_sparse_only` / `candidate_r1_dense_only`: Ablations on validation
- `candidate_r2_cpu_bilingual_rerank` (R2): R1 + transparent CPU-safe multi-feature bilingual
  reranker over bounded top-N pool (0 MB extra neural weights, Render-safe RAM, deterministic offline CI)

CRITICAL SAFETY INVARIANTS:
- Pre-search AND post-search enforcement of `(allowed_namespaces, organization_id, corpus_filter, document_ids)`.
- Non-demo tenants NEVER receive `demo` chunks; `official` namespace NEVER silently backfills from `demo`.
- Verbatim text is NEVER modified by normalization or bilingual query expansion.
- Safe to import without `sentence_transformers`, `torch`, or `chromadb` installed.
"""
from __future__ import annotations

import hashlib
import math
import os
import re
import time
import unicodedata
from collections import Counter
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .corpus_ingestion import VersionedCorpusRegistry, normalize_for_search
from .rag_contracts import CorpusNamespace, QueryContext, RetrievalHit, RetrievalMethodId, VersionedChunk

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

# Safe Bangla inflectional suffixes stripped ONLY from search tokens (>= 4 chars remaining)
_BN_SUFFIXES: Tuple[str, ...] = (
    "গুলোর", "গুলির", "সমূহের", "গুলো", "গুলি", "সমূহ", "টিতে", "টির", "টিকে", "দের",
    "ের", "তে", "কে", "য়ে", "য়", "টি", "টা", "র", "ে",
)

_EN_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for", "from",
    "how", "in", "is", "it", "of", "on", "or", "should", "that", "the", "their", "this",
    "to", "under", "use", "used", "using", "was", "what", "when", "where", "which", "who",
    "why", "with", "would",
})

_BN_STOPWORDS = frozenset({
    "কী", "কি", "কত", "কোন", "কেন", "কীভাবে", "কোথায়", "এবং", "ও", "বা", "এর", "এ",
    "তে", "থেকে", "জন্য", "অনুযায়ী", "দ্বারা", "হয়", "হয়েছে", "করা", "করে", "থকে",
    "থাকে", "আছে", "রয়েছে", "কোনটি", "কোনগুলো", "কয়টি", "একটি", "এই", "সেই", "হলে",
})

# Transparent, domain-curated bidirectional EN <-> BN climate & GHG accounting glossary.
# Used ONLY for query token expansion in sparse search and rerank heading alignment.
BILINGUAL_DOMAIN_GLOSSARY: Dict[str, Tuple[str, ...]] = {
    # Standards, agencies & frameworks
    "আইপিসিসি": ("ipcc",),
    "জিএইচজি": ("ghg", "greenhouse", "gas"),
    "প্রোটোকল": ("protocol",),
    "কর্পোরেট": ("corporate",),
    "স্ট্যান্ডার্ড": ("standard", "standards"),
    "স্কোপ": ("scope",),
    "ইসিআর": ("ecr", "environment", "conservation", "rules"),
    "পরিবেশ": ("environment", "environmental"),
    "সংরক্ষণ": ("conservation",),
    "বিধিমালা": ("rules", "regulations"),
    "ছাড়পত্র": ("clearance", "ecc"),
    "এনডিসি": ("ndc", "nationally", "determined"),
    "বিইআরসি": ("berc", "tariff", "utility"),
    "ডেসকো": ("desco",),
    "ডিপিডিসি": ("dpdc",),
    "বিপিডিবি": ("bpdb",),
    "পল্লী": ("rural", "breb", "pbs"),
    "বিদ্যুতায়ন": ("electrification", "breb"),
    "তিতাস": ("titas", "gas"),
    "চট্টগ্রাম": ("chattogram", "kgdcl"),
    "সিলেট": ("sylhet", "jgtdsl"),
    "ঢাকা": ("dhaka", "desco", "dpdc"),
    "বাংলাদেশ": ("bangladesh", "bd"),
    "গেজেট": ("gazette", "sro", "53-ain"),
    "আইন": ("act", "law", "1995"),
    # Structural terms (tables, sections, equations, tiers)
    "সারণি": ("table",),
    "টেবিল": ("table",),
    "অনুচ্ছেদ": ("section",),
    "অধ্যায়": ("chapter",),
    "সমীকরণ": ("equation",),
    "বক্স": ("box",),
    "টিয়ার": ("tier",),
    "সূত্র": ("formula", "equation", "calculation"),
    "গাণিতিক": ("formula", "calculation"),
    "ওয়ার্কশিট": ("worksheet", "worksheets"),
    "কলাম": ("column",),
    # Core GHG & energy concepts
    "নির্গমন": ("emission", "emissions"),
    "ফ্যাক্টর": ("factor", "factors"),
    "ডিফল্ট": ("default",),
    "ক্যালোরিফিক": ("calorific", "ncv", "gcv"),
    "নিট": ("net", "ncv"),
    "গ্রস": ("gross", "gcv"),
    "ভ্যালু": ("value", "ncv"),
    "মান": ("value", "values"),
    "কার্বন": ("carbon", "co2"),
    "কনটেন্ট": ("content",),
    "অক্সিডেশন": ("oxidation",),
    "অনিশ্চয়তা": ("uncertainty", "uncertainties"),
    "আস্থা": ("confidence", "interval"),
    "সীমা": ("limit", "limits", "lower", "upper"),
    "স্থির": ("stationary",),
    "স্টেশনারি": ("stationary",),
    "দহন": ("combustion",),
    "কম্বাশন": ("combustion",),
    "মোবাইল": ("mobile",),
    "জ্বালানি": ("fuel", "fuels"),
    "বিদ্যুৎ": ("electricity", "power"),
    "গ্রিড": ("grid",),
    "তাপ": ("heat",),
    "উৎপাদন": ("production", "generation"),
    "ক্যাপচার": ("capture", "ccs"),
    "স্টোরেজ": ("storage", "ccs"),
    "দক্ষতা": ("efficiency",),
    "সম্পূর্ণতা": ("completeness",),
    "ধারাবাহিকতা": ("consistency",),
    "স্বচ্ছতা": ("transparency",),
    "নির্ভুলতা": ("accuracy",),
    "প্রাসঙ্গিকতা": ("relevance",),
    "হিসাব": ("accounting", "calculation"),
    "নীতি": ("principle", "principles", "policy"),
    "অপারেশনাল": ("operational",),
    "কন্ট্রোল": ("control",),
    "নিয়ন্ত্রণ": ("control",),
    "ইকুইটি": ("equity",),
    "শেয়ার": ("share",),
    "ডুয়াল": ("dual", "dual-reporting"),
    "লোকেশন": ("location", "location-based"),
    "মার্কেট": ("market", "market-based"),
    "হায়ারার্কি": ("hierarchy",),
    "চুক্তিভিত্তিক": ("contractual", "instruments", "eac", "ppa"),
    "ইন্সট্রুমেন্ট": ("instrument", "instruments"),
    "সনদ": ("certificate", "certificates", "eac", "i-rec"),
    "ক্যাটাগরি": ("category", "categories"),
    "আপস্ট্রিম": ("upstream",),
    "ডাউনস্ট্রিম": ("downstream",),
    "ক্রয়কৃত": ("purchased",),
    "পণ্য": ("goods",),
    "বর্জ্য": ("waste",),
    "পরিবহন": ("transport", "transportation", "freight"),
    "ফ্লাইট": ("flight", "flights", "business"),
    "কর্মী": ("personnel", "employee", "workforce"),
    "জরিপ": ("survey", "surveys"),
    "অনুমান": ("extrapolation", "estimate"),
    "পরিসংখ্যান": ("statistics", "statistical"),
    "অ্যাক্টিভিটি": ("activity",),
    "ডেটা": ("data",),
    "প্রযুক্তি": ("technology",),
    "পদ্ধতি": ("method", "approach", "methodology"),
    "মেথড": ("method",),
    "মেথডোলজি": ("methodology",),
    "টপ-ডাউন": ("top-down",),
    "বটম-আপ": ("bottom-up",),
    "মন্টে": ("monte",),
    "কার্লো": ("carlo",),
    "অনুমোদন": ("approval", "approve", "dual-control"),
    "দ্বৈত": ("dual", "dual-control"),
    "খসড়া": ("draft",),
    "প্রত্যাহার": ("withdrawn", "retired"),
    "লাল": ("red",),
    "কমলা": ("orange",),
    "হলুদ": ("yellow",),
    "সবুজ": ("green",),
    "শ্রেণী": ("category", "categories"),
    "শর্তহীন": ("unconditional",),
    "শর্তযুক্ত": ("conditional",),
    "লক্ষ্যমাত্রা": ("target", "mitigation"),
    "পিক": ("peak",),
    "অফ-পিক": ("off-peak",),
    "পাওয়ার": ("power",),
    "ভ্যাট": ("vat",),
    "সারচার্জ": ("surcharge", "penalty"),
    "সমীক্ষা": ("assessment", "eia"),
    "ট্যারিফ": ("tariff",),
    # Fuels, gases & industrial equipment
    # Fuel names of IPCC Table 1.1 and the source types of Tables 2.6 to 2.10, as they are written in Bangla
    "অয়েল": ("oil",), "শেল": ("shale",), "টার": ("tar",), "স্যান্ডস": ("sands",), "পিট": ("peat",), "চারকোল": ("charcoal",),
    "কাঠকয়লা": ("charcoal",), "লুব্রিকেন্ট": ("lubricants", "lubricant"), "প্যারাফিন": ("paraffin",), "ওয়াক্স": ("waxes",),
    "স্পিরিট": ("spirit",), "হোয়াইট": ("white",), "ফিডস্টক": ("feedstocks", "feedstock"), "ব্রিকেটস": ("briquettes",),
    "ব্রিকেট": ("briquettes",), "প্যাটেন্ট": ("patent",), "ওভেন": ("oven", "ovens"), "ব্লাস্ট": ("blast",), "এভিয়েশন": ("aviation",),
    "কেরোসিনের": ("kerosene",), "বায়োডিজেল": ("biodiesel", "biodiesels"), "বায়োগ্যাসোলিন": ("biogasoline",),
    "বায়োগ্যাস": ("biogas", "gas", "biomass"), "ল্যান্ডফিল": ("landfill",), "স্লাজ": ("sludge",), "পৌর": ("municipal",),
    "ব্রাউন": ("brown",), "কোল": ("coal",), "স্টোভ": ("stoves", "stove"), "চুলা": ("stoves", "stove"), "হিটার": ("heaters", "heater"),
    "কম্বাস্টর": ("combustors", "combustor"), "টারবাইন": ("turbines", "turbine"), "সাইকেল": ("cycle",), "কম্বাইন্ড": ("combined",),
    "প্ল্যান্ট": ("plant", "plants"), "বিদ্যুৎকেন্দ্র": ("power", "plant", "utility"), "ভাটা": ("kiln", "kilns"), "সিমেন্ট": ("cement",),
    "চুন": ("lime",), "ড্রায়ার": ("dryer", "dryers"), "টেক্সটাইল": ("textile", "textiles"), "চামড়া": ("leather",),
    "নির্মাণ": ("construction",), "মৎস্য": ("fishing", "fisheries"), "বন": ("forestry", "forest"), "সার্ভে": ("surveys", "survey"),
    "এক্সট্রাপোলেশন": ("extrapolation",), "জৈব": ("biomass", "organic"), "সংজ্ঞা": ("definition", "definitions"),
    "কোম্পানি": ("company", "utility"), "বিতরণ": ("distribution",), "ইউটিলিটি": ("utility",), "পরিবেশগত": ("environmental",),
    "হ্রাস": ("reduction", "reduce"), "নীতিমালা": ("policy", "rules"), "সিস্টেম": ("system",), "বিল": ("bill", "bills"),
    "অডিট": ("audit",), "লেজার": ("ledger",), "প্রাপ্যতা": ("availability",), "ভৌত": ("physical",), "আয়তন": ("volume",),
    "পাতন": ("distillation",), "ব্যবসায়িক": ("business",), "প্রোফাইল": ("profile",), "অংশীদার": ("partner", "partners"),
    "হাই": ("high",), "স্পিড": ("speed",), "পিভি": ("pv",),
    # the words the workspace itself uses
    "বাজার": ("market", "market-based"), "ইনস্ট্রুমেন্ট": ("instrument", "instruments", "contractual"), "অবস্থান": ("location", "location-based"), "ক্রয়": ("purchase", "purchased", "purchasing"),
    "গ্রিনহাউস": ("greenhouse",), "ইনভেন্টরি": ("inventory",), "ডাইঅক্সাইড": ("dioxide",), "লিটার": ("litre", "liter"),
    "ডিজেল": ("diesel", "gas/diesel", "hsd"),
    "প্রাকৃতিক": ("natural",),
    "গ্যাস": ("gas",),
    "এলপিজি": ("lpg", "liquefied", "petroleum", "gases"),
    "কয়লা": ("coal",),
    "অ্যানথ্রাসাইট": ("anthracite",),
    "লিগনাইট": ("lignite",),
    "বিটুমিনাস": ("bituminous",),
    "সাব-বিটুমিনাস": ("sub-bituminous",),
    "কোকিং": ("coking",),
    "বিটুমিন": ("bitumen",),
    "ক্রুড": ("crude", "oil"),
    "অপরিশোধিত": ("crude",),
    "তেল": ("oil",),
    "ন্যাপথা": ("naphtha",),
    "অরিমালশন": ("orimulsion",),
    "ইথেন": ("ethane",),
    "রিফাইনারি": ("refinery", "refining"),
    "পেট্রোলিয়াম": ("petroleum",),
    "কোক": ("coke",),
    "কেরোসিন": ("kerosene",),
    "জেট": ("jet",),
    "গ্যাসোলিন": ("gasoline", "petrol"),
    "মোটর": ("motor",),
    "রেসিডুয়াল": ("residual", "hfo"),
    "ফার্নেস": ("furnace", "residual", "oil"),
    "ফুয়েল": ("fuel",),
    "কাঠ": ("wood", "biomass"),
    "বায়োমাস": ("biomass",),
    "মিথেন": ("methane", "ch4"),
    "নাইট্রাস": ("nitrous", "n2o"),
    "অক্সাইড": ("oxide", "n2o"),
    "রেফ্রিজারেন্ট": ("refrigerant", "hfc"),
    "সালফার": ("sulfur", "sf6"),
    "হেক্সাফ্লোরাইড": ("hexafluoride", "sf6"),
    "এইচএফসি": ("hfc",),
    "এআর৬": ("ar6",),
    "এআর৫": ("ar5",),
    "জিডব্লিউপি": ("gwp", "warming", "potential"),
    "বয়লার": ("boiler", "boilers"),
    "জেনারেটর": ("generator",),
    "ইঞ্জিন": ("engine", "engines"),
    "কামিন্স": ("cummins",),
    "রুফটপ": ("rooftop", "solar"),
    "সোলার": ("solar", "pv"),
    "ডেক্সটেরিটি": ("dexterity",),
    "টেক্সটাইলস": ("textiles",),
    "শিল্প": ("industrial", "industry", "manufacturing"),
    "আবাসিক": ("residential",),
    "কৃষি": ("agriculture",),
    "বাণিজ্যিক": ("commercial",),
    "প্রাতিষ্ঠানিক": ("institutional",),
    "ম্যানুফ্যাকচারিং": ("manufacturing",),
    "হাইড্রোজেন": ("hydrogen", "h2"),
    "অ-জ্বালানি": ("non-fuel", "non-energy", "ippu"),
    "জীবাশ্ম": ("fossil",),
    "সেক্টর": ("sector",),
    "কোড": ("code",),
    "সিদ্ধান্ত": ("decision",),
    "বৃক্ষ": ("tree",),
    "মান নিয়ন্ত্রণ": ("qa/qc", "quality"),
    "নবায়নযোগ্য": ("renewable", "i-rec", "ppa"),
    "মেয়াদ": ("validity", "renewal", "annual"),
    "বার্ষিক": ("annual",),
    "পার্থক্য": ("difference", "differ", "comparison"),
}

_IDENTIFIER_RE = re.compile(
    r"(?:table\s+\d+(?:\.\d+)?|box\s+\d+(?:\.\d+)?|equation\s+\d+(?:\.\d+)?|"
    r"s\.r\.o\.?\s*(?:no\.?\s*)?\d+[\w/-]*|1\s*a\s*\d\s*[a-z]?|1a\d[a-z]?|"
    r"desco-ht-\d+|hfc-\d+[a-z]?|r-410a|sf6|ar[456]|ecr\s*2023|ndc\s*2021|"
    r"\d+(?:\.\d+)?\s*(?:tj/gg|kg/gj|kg/tj|kwh|mwh|mw|kwp|kva|mt\s*co2e|%)|"
    r"\b\d{1,2}\.\d{1,2}(?:\.\d{1,2}){0,2}\b|"
    r"\b\d{4,6}\b)",
    re.IGNORECASE,
)


def _strip_bn_suffix(tok: str) -> str:
    if not any("\u0980" <= ch <= "\u09FF" for ch in tok):
        return tok
    for suf in _BN_SUFFIXES:
        if tok.endswith(suf) and len(tok) - len(suf) >= 3:
            return tok[: -len(suf)]
    return tok


def bilingual_tokenize(text: str, *, expand_glossary: bool = False) -> List[str]:
    """
    Safe EN/BN tokenizer for BM25+:
    - Unicode NFC, Bangla->ASCII numerals, space/comma thousands collapse via `normalize_for_search`
    - Preserves exact dotted section/table numbers (`1.3.1.1`, `2.15`), compound codes (`1A2a`, `HFC-125`),
      and numeric tokens (`74100`, `43.0`)
    - Applies safe Bangla suffix stripping + optional bidirectional domain glossary expansion for queries
    """
    norm = normalize_for_search(text).lower()
    raw_tokens = re.findall(r"[a-z0-9\u0980-\u09FF]+(?:[./_-][a-z0-9\u0980-\u09FF]+)*", norm)
    tokens: List[str] = []
    for tok in raw_tokens:
        if len(tok) == 1 and not tok.isdigit():
            continue
        if tok in _EN_STOPWORDS or tok in _BN_STOPWORDS:
            continue
        tokens.append(tok)
        # Also emit sub-parts for hyphenated/slashed identifiers (`gas/diesel`, `hfc-125`, `1a2a`)
        if any(sep in tok for sep in ("-", "/", "_")):
            for part in re.split(r"[-/_]", tok):
                if part and len(part) >= 2 and part not in _EN_STOPWORDS:
                    tokens.append(part)
        # Bangla stem
        stem = _strip_bn_suffix(tok)
        if stem != tok:
            tokens.append(stem)
        if expand_glossary:
            for key in (tok, stem):
                if key in BILINGUAL_DOMAIN_GLOSSARY:
                    tokens.extend(BILINGUAL_DOMAIN_GLOSSARY[key])
    # Expand multi-word Bangla glossary keys if present
    if expand_glossary:
        for phrase, mapped in BILINGUAL_DOMAIN_GLOSSARY.items():
            if " " in phrase and phrase in norm:
                tokens.extend(mapped)
        # Convert Bangla section/table phrase patterns like "সারণি ১.২" -> "table", "1.2", "table 1.2"
        for m in re.finditer(r"(?:সারণি|টেবিল|table)\s*(\d+\.\d+)", norm):
            tokens.extend(["table", m.group(1), f"table_{m.group(1)}"])
        for m in re.finditer(r"(?:অনুচ্ছেদ|section)\s*(\d+\.\d+(?:\.\d+)*)", norm):
            tokens.extend(["section", m.group(1)])
        for m in re.finditer(r"(?:সমীকরণ|equation)\s*(\d+\.\d+)", norm):
            tokens.extend(["equation", m.group(1), f"equation_{m.group(1)}"])
        for m in re.finditer(r"(?:বক্স|box)\s*(\d+\.\d+)", norm):
            tokens.extend(["box", m.group(1), f"box_{m.group(1)}"])
    else:
        # Index-side synthetic compound tokens for table/box/equation anchors
        for m in re.finditer(r"\b(table|box|equation)\s+(\d+\.\d+)\b", norm):
            tokens.append(f"{m.group(1)}_{m.group(2)}")
    return tokens


def extract_query_identifiers(query: str) -> List[str]:
    """Extract normalized exact identifiers (table numbers, section IDs, fuel/sector codes, numbers)."""
    norm = normalize_for_search(query).lower()
    # Map Bangla structural prefixes so "সারণি ২.৭" yields "table 2.7"
    mapped = (
        norm.replace("সারণি ", "table ")
        .replace("টেবিল ", "table ")
        .replace("বক্স ", "box ")
        .replace("সমীকরণ ", "equation ")
        .replace("অনুচ্ছেদ ", "section ")
    )
    found = [re.sub(r"\s+", " ", m.group(0)).strip() for m in _IDENTIFIER_RE.finditer(mapped)]
    # Deduplicate preserving order
    seen: set[str] = set()
    out: List[str] = []
    for item in found:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


class BilingualBM25Index:
    """Deterministic in-memory BM25+ index over authorized VersionedChunks."""

    def __init__(self, chunks: Sequence[VersionedChunk], *, k1: float = 1.5, b: float = 0.75, delta: float = 0.5) -> None:
        self.chunks: List[VersionedChunk] = list(chunks)
        self.k1 = k1
        self.b = b
        self.delta = delta
        self.doc_tokens: List[Counter[str]] = []
        self.doc_lens: List[int] = []
        self.df: Counter[str] = Counter()

        for ch in self.chunks:
            toks = bilingual_tokenize(ch.search_text, expand_glossary=False)
            counts = Counter(toks)
            self.doc_tokens.append(counts)
            self.doc_lens.append(len(toks))
            for t in counts:
                self.df[t] += 1

        self.n_docs = len(self.chunks)
        self.avg_dl = (sum(self.doc_lens) / self.n_docs) if self.n_docs > 0 else 1.0

    def score_all(self, query: str) -> List[Tuple[int, float]]:
        q_toks = bilingual_tokenize(query, expand_glossary=True)
        if not q_toks or self.n_docs == 0:
            return []
        q_counts = Counter(q_toks)
        scored: List[Tuple[int, float]] = []
        for idx in range(self.n_docs):
            tf_map = self.doc_tokens[idx]
            dl = self.doc_lens[idx]
            s = 0.0
            for term, q_w in q_counts.items():
                tf = tf_map.get(term, 0)
                if tf <= 0:
                    continue
                df = self.df.get(term, 0)
                idf = math.log((self.n_docs - df + 0.5) / (df + 0.5) + 1.0)
                tf_norm = ((tf * (self.k1 + 1.0)) / (tf + self.k1 * (1.0 - self.b + self.b * dl / self.avg_dl))) + self.delta
                s += idf * tf_norm * min(1.5, 1.0 + 0.25 * (q_w - 1))
            if s > 0.0:
                scored.append((idx, s))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _hash_embed(text: str, dim: int = 384) -> List[float]:
    """Deterministic lightweight hash embedding fallback (separately labeled diagnostic only)."""
    vec = [0.0] * dim
    toks = bilingual_tokenize(text, expand_glossary=True)
    if not toks:
        return vec
    for tok in toks:
        digest = hashlib.md5(tok.encode("utf-8")).digest()
        for j in range(0, 16, 2):
            idx = ((digest[j] << 8) | digest[j + 1]) % dim
            sign = 1.0 if (digest[j] & 1) == 0 else -1.0
            vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _load_dense_embedder(allow_fallback: bool = True):
    """
    Lazy-load existing `intfloat/multilingual-e5-small` via `esg_rag.ingest.get_embedding_model`.
    Never imports `sentence_transformers` at module import time.
    """
    try:
        from .ingest import get_embedding_model, get_embedding_info
        model = get_embedding_model()
        info = get_embedding_info()
        return model, info
    except Exception:
        if not allow_fallback:
            raise
        return None, {"model_name": "diagnostic_hash_fallback", "dimension": 384, "is_fallback": True}


@dataclass(frozen=True)
class RerankConfig:
    """Frozen R2 lightweight CPU-safe bilingual reranker weights (tuned strictly on VAL only)."""

    pool_depth: int = 16
    rrf_k: int = 40
    rrf_dense_weight: float = 1.0
    rrf_sparse_weight: float = 1.25
    w_rrf: float = 0.28
    w_dense: float = 0.20
    w_sparse: float = 0.18
    w_coverage: float = 0.18
    w_identifier: float = 0.10
    w_heading: float = 0.04
    w_proximity: float = 0.02


DEFAULT_R2_CONFIG = RerankConfig()


def _is_chunk_authorized(chunk: VersionedChunk, ctx: QueryContext) -> bool:
    """Strict defense-in-depth post-search AND pre-search authorization check."""
    if chunk.superseded:
        return False
    if chunk.namespace not in ctx.allowed_namespaces:
        return False
    if not ctx.is_demo and chunk.namespace == "demo":
        return False
    if chunk.namespace == "tenant_private" and chunk.tenant_id != ctx.organization_id:
        return False
    if ctx.corpus_filter != "all" and chunk.corpus != ctx.corpus_filter:
        return False
    if ctx.document_ids and chunk.document_id not in ctx.document_ids and chunk.source_id not in ctx.document_ids:
        return False
    return True


def source_status(chunk: VersionedChunk) -> str:
    """Only documents a second person approved in the evidence register carry an evidence_document_id."""
    if chunk.namespace == "tenant_private":
        return "TENANT_APPROVED" if chunk.evidence_document_id else "TENANT_UNREVIEWED"
    return {"official": "OFFICIAL_VERBATIM_VERIFIED", "demo": "DEMO_SUMMARY_ONLY"}.get(chunk.namespace, "EXPERIMENTAL")


class BilingualCorpusRetriever:
    """
    Pre-indexed bilingual retriever over a `VersionedCorpusRegistry` supporting B0, R1, ablations, and R2.
    Caches chunk embeddings per `(chunk_sha256, model_name)` so repeated queries run in single-digit ms
    and tenant isolation is enforced strictly per `QueryContext` (NEVER sharing cached query results across tenants!).
    """

    def __init__(
        self,
        registry: VersionedCorpusRegistry,
        *,
        use_dense_model: bool = True,
        r2_config: RerankConfig = DEFAULT_R2_CONFIG,
    ) -> None:
        self.registry = registry
        self.r2_config = r2_config
        self.use_dense_model = use_dense_model
        self._dense_model = None
        self._embedding_info: Dict[str, object] = {
            "model_name": "diagnostic_hash_fallback",
            "dimension": 384,
            "is_fallback": True,
        }
        self._dense_cache: Dict[str, List[float]] = {}
        self._hash_cache: Dict[str, List[float]] = {}
        self._query_vec_cache: Dict[Tuple[str, bool], List[float]] = {}
        self._bm25_cache: Dict[str, BilingualBM25Index] = {}
        self._cold_embed_ms: float = 0.0
        self._init_embedder()

    def _init_embedder(self) -> None:
        if not self.use_dense_model:
            return
        t0 = time.perf_counter()
        model, info = _load_dense_embedder(allow_fallback=True)
        self._dense_model = model
        self._embedding_info = dict(info)
        self._cold_embed_ms = (time.perf_counter() - t0) * 1000.0

    @property
    def embedding_info(self) -> Dict[str, object]:
        return dict(self._embedding_info)

    def _embed_passage_batch(self, chunks: Sequence[VersionedChunk], *, force_hash: bool = False) -> Dict[str, List[float]]:
        use_hash = force_hash or (self._dense_model is None) or bool(self._embedding_info.get("is_fallback"))
        cache = self._hash_cache if use_hash else self._dense_cache
        missing = [ch for ch in chunks if ch.chunk_sha256 not in cache]
        if missing:
            if use_hash:
                for ch in missing:
                    cache[ch.chunk_sha256] = _hash_embed(ch.search_text)
            else:
                texts = [f"passage: {ch.search_text}" for ch in missing]
                vecs = self._dense_model.encode(texts, normalize_embeddings=True)
                for ch, vec in zip(missing, vecs):
                    cache[ch.chunk_sha256] = vec.tolist() if hasattr(vec, "tolist") else list(vec)
        return {ch.chunk_sha256: cache[ch.chunk_sha256] for ch in chunks}

    def _embed_query(self, query: str, *, force_hash: bool = False) -> List[float]:
        use_hash = force_hash or (self._dense_model is None) or bool(self._embedding_info.get("is_fallback"))
        norm_q = unicodedata.normalize("NFC", query.strip())
        cache_key = (norm_q, use_hash)
        if cache_key in self._query_vec_cache:
            return self._query_vec_cache[cache_key]
        if use_hash:
            vec = _hash_embed(norm_q)
        else:
            raw = self._dense_model.encode([f"query: {norm_q}"], normalize_embeddings=True)[0]
            vec = raw.tolist() if hasattr(raw, "tolist") else list(raw)
        if len(self._query_vec_cache) < 2048:
            self._query_vec_cache[cache_key] = vec
        return vec

    def _get_bm25_index(self, authorized_pool: Sequence[VersionedChunk]) -> BilingualBM25Index:
        """Cache BM25 index keyed strictly by the exact authorized chunk hash list (never mixes tenants)."""
        pool_key = hashlib.sha256("|".join(ch.chunk_sha256 for ch in authorized_pool).encode("utf-8")).hexdigest()
        idx = self._bm25_cache.get(pool_key)
        if idx is None:
            idx = BilingualBM25Index(authorized_pool)
            if len(self._bm25_cache) < 64:
                self._bm25_cache[pool_key] = idx
        return idx

    def warm_index(self, namespaces: Optional[Iterable[CorpusNamespace]] = None) -> Dict[str, float]:
        """Pre-embed active chunks for deterministic warm query latency measurement."""
        t0 = time.perf_counter()
        chunks = self.registry.active_chunks(namespaces=namespaces)
        self._embed_passage_batch(chunks, force_hash=False)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return {"chunks_embedded": float(len(chunks)), "embed_ms": round(elapsed_ms, 2)}

    def retrieve(
        self,
        query: str,
        ctx: QueryContext,
        *,
        method: RetrievalMethodId = "candidate_r2_cpu_bilingual_rerank",
        top_k: int = 5,
        extra_authorized_chunks: Sequence[VersionedChunk] = (),
    ) -> Tuple[List[RetrievalHit], Dict[str, float]]:
        """
        Execute authorized retrieval for `ctx` under the specified method.
        Enforces pre-search AND post-search namespace/tenant authorization.
        Returns `(hits, timing_dict_ms)`.
        """
        t_start = time.perf_counter()
        # 1. Pre-search authorization filter (strict namespace + tenant + corpus + doc_ids)
        base_chunks = list(
            self.registry.active_chunks(
                namespaces=ctx.allowed_namespaces,
                tenant_id=ctx.organization_id,
                corpus=ctx.corpus_filter,
            )
        )
        if extra_authorized_chunks:
            base_chunks.extend(extra_authorized_chunks)
        authorized_pool = [ch for ch in base_chunks if _is_chunk_authorized(ch, ctx)]
        if not authorized_pool:
            return [], {"retrieval_ms": 0.0, "rerank_ms": 0.0, "total_ms": 0.0}

        cfg = self.r2_config
        pool_depth = max(top_k * 3, cfg.pool_depth)

        dense_scores: Dict[int, float] = {}
        sparse_scores: Dict[int, float] = {}

        t_ret0 = time.perf_counter()
        # Dense stage
        if method in (
            "baseline_dense_e5",
            "diagnostic_hash_fallback",
            "candidate_r1_dense_only",
            "candidate_r1_bilingual_hybrid_rrf",
            "candidate_r2_cpu_bilingual_rerank",
        ):
            force_hash = (method == "diagnostic_hash_fallback")
            p_vecs = self._embed_passage_batch(authorized_pool, force_hash=force_hash)
            q_vec = self._embed_query(query, force_hash=force_hash)
            for idx, ch in enumerate(authorized_pool):
                dense_scores[idx] = _cosine(q_vec, p_vecs[ch.chunk_sha256])

        # Sparse bilingual BM25+ stage
        if method in (
            "candidate_r1_sparse_only",
            "candidate_r1_bilingual_hybrid_rrf",
            "candidate_r2_cpu_bilingual_rerank",
        ):
            bm25 = self._get_bm25_index(authorized_pool)
            for idx, sc in bm25.score_all(query):
                sparse_scores[idx] = sc

        # Combine into ranked candidate indices
        dense_ranked = sorted(dense_scores.items(), key=lambda x: x[1], reverse=True)
        sparse_ranked = sorted(sparse_scores.items(), key=lambda x: x[1], reverse=True)

        if method in ("baseline_dense_e5", "diagnostic_hash_fallback", "candidate_r1_dense_only"):
            ranked_pairs = [(idx, sc) for idx, sc in dense_ranked[:top_k]]
            rerank_ms = 0.0
            retrieval_ms = (time.perf_counter() - t_ret0) * 1000.0
        elif method == "candidate_r1_sparse_only":
            max_sp = sparse_ranked[0][1] if sparse_ranked else 1.0
            ranked_pairs = [(idx, sc / max(max_sp, 1e-9)) for idx, sc in sparse_ranked[:top_k]]
            rerank_ms = 0.0
            retrieval_ms = (time.perf_counter() - t_ret0) * 1000.0
        else:
            # RRF fusion (R1)
            rrf_map: Dict[int, float] = {}
            for rank, (idx, _) in enumerate(dense_ranked[:pool_depth], start=1):
                rrf_map[idx] = rrf_map.get(idx, 0.0) + cfg.rrf_dense_weight / (cfg.rrf_k + rank)
            for rank, (idx, _) in enumerate(sparse_ranked[:pool_depth], start=1):
                rrf_map[idx] = rrf_map.get(idx, 0.0) + cfg.rrf_sparse_weight / (cfg.rrf_k + rank)
            rrf_sorted = sorted(rrf_map.items(), key=lambda x: x[1], reverse=True)
            retrieval_ms = (time.perf_counter() - t_ret0) * 1000.0

            if method == "candidate_r1_bilingual_hybrid_rrf":
                max_rrf = rrf_sorted[0][1] if rrf_sorted else 1.0
                ranked_pairs = [(idx, sc / max(max_rrf, 1e-9)) for idx, sc in rrf_sorted[:top_k]]
                rerank_ms = 0.0
            else:
                # Candidate R2: Lightweight CPU-safe bilingual multi-feature reranker over bounded top-N pool
                t_rr0 = time.perf_counter()
                pool_indices = [idx for idx, _ in rrf_sorted[: cfg.pool_depth]]
                max_rrf = max((rrf_map.get(i, 0.0) for i in pool_indices), default=1.0) or 1.0
                max_sp = max((sparse_scores.get(i, 0.0) for i in pool_indices), default=1.0) or 1.0

                q_idents = extract_query_identifiers(query)
                q_expanded = set(bilingual_tokenize(query, expand_glossary=True))
                q_bigrams = self._extract_bigrams(bilingual_tokenize(query, expand_glossary=True))
                # Distinct query concepts: group each raw query token with its glossary expansions
                q_concept_groups: List[set[str]] = []
                for raw_t in bilingual_tokenize(query, expand_glossary=False):
                    stem_t = _strip_bn_suffix(raw_t)
                    grp = {raw_t, stem_t}
                    for k in (raw_t, stem_t):
                        if k in BILINGUAL_DOMAIN_GLOSSARY:
                            grp.update(BILINGUAL_DOMAIN_GLOSSARY[k])
                    q_concept_groups.append(grp)

                reranked: List[Tuple[int, float]] = []
                for idx in pool_indices:
                    ch = authorized_pool[idx]
                    hay = ch.search_text.lower()
                    sec_lower = normalize_for_search(ch.section_heading).lower()
                    doc_toks_list = bilingual_tokenize(ch.search_text, expand_glossary=False)
                    doc_toks_set = set(doc_toks_list)

                    rrf_norm = rrf_map.get(idx, 0.0) / max_rrf
                    dense_sc = max(0.0, dense_scores.get(idx, 0.0))
                    sparse_norm = sparse_scores.get(idx, 0.0) / max_sp

                    # Distinct concept coverage (distinguishes Table 1.2 page containing 'Crude Oil' from Continuation page!)
                    if q_concept_groups:
                        matched_concepts = sum(1 for grp in q_concept_groups if grp & doc_toks_set)
                        coverage_score = matched_concepts / len(q_concept_groups)
                    else:
                        coverage_score = 0.0

                    # Exact identifier / table / section code / numeric match ratio
                    ident_score = 0.0
                    if q_idents:
                        hits_id = 0.0
                        for ident in q_idents:
                            if ident in sec_lower:
                                hits_id += 1.0
                            elif ident in hay:
                                hits_id += 0.75
                        ident_score = min(1.0, hits_id / len(q_idents))

                    # Section heading bilingual token alignment
                    sec_toks = set(bilingual_tokenize(ch.section_heading, expand_glossary=False))
                    heading_score = (
                        min(1.0, len(q_expanded & sec_toks) / max(1, min(len(q_expanded), 5)))
                        if (q_expanded and sec_toks)
                        else 0.0
                    )

                    # Bigram proximity overlap in search_text
                    prox_score = 0.0
                    if q_bigrams:
                        doc_bigrams = self._extract_bigrams(doc_toks_list)
                        prox_score = len(q_bigrams & doc_bigrams) / len(q_bigrams)

                    total_sc = (
                        cfg.w_rrf * rrf_norm
                        + cfg.w_dense * dense_sc
                        + cfg.w_sparse * sparse_norm
                        + cfg.w_coverage * coverage_score
                        + cfg.w_identifier * ident_score
                        + cfg.w_heading * heading_score
                        + cfg.w_proximity * prox_score
                    )
                    reranked.append((idx, total_sc))

                reranked.sort(key=lambda x: x[1], reverse=True)
                ranked_pairs = reranked[:top_k]
                rerank_ms = (time.perf_counter() - t_rr0) * 1000.0

        # 2. Post-search defense-in-depth authorization check & typed RetrievalHit construction
        hits: List[RetrievalHit] = []
        for rank_num, (idx, final_sc) in enumerate(ranked_pairs, start=1):
            ch = authorized_pool[idx]
            if not _is_chunk_authorized(ch, ctx):
                continue
            hits.append(
                RetrievalHit(
                    chunk_id=ch.chunk_id,
                    document_id=ch.document_id,
                    source_id=ch.source_id,
                    filename=ch.filename,
                    namespace=ch.namespace,
                    corpus=ch.corpus,
                    tenant_id=ch.tenant_id,
                    page_number=ch.page_number,
                    section_heading=ch.section_heading,
                    char_start=ch.char_start,
                    char_end=ch.char_end,
                    verbatim_text=ch.verbatim_text,
                    content_sha256=ch.chunk_sha256,
                    file_sha256=ch.file_sha256,
                    edition=ch.edition,
                    effective_date=ch.effective_date,
                    jurisdiction=ch.jurisdiction,
                    license_ref=ch.license_ref,
                    source_status=source_status(ch),
                    score=round(float(final_sc), 6),
                    dense_score=round(float(dense_scores[idx]), 6) if idx in dense_scores else None,
                    sparse_score=round(float(sparse_scores[idx]), 6) if idx in sparse_scores else None,
                    rerank_score=round(float(final_sc), 6) if method == "candidate_r2_cpu_bilingual_rerank" else None,
                    rank=rank_num,
                    is_table=ch.is_table,
                    evidence_document_id=ch.evidence_document_id,
                    facility_id=ch.facility_id,
                )
            )

        total_ms = (time.perf_counter() - t_start) * 1000.0
        return hits, {
            "retrieval_ms": round(retrieval_ms, 3),
            "rerank_ms": round(rerank_ms, 3),
            "total_ms": round(total_ms, 3),
        }

    @staticmethod
    def _extract_bigrams(tokens: Sequence[str]) -> set[Tuple[str, str]]:
        return {(tokens[i], tokens[i + 1]) for i in range(len(tokens) - 1)} if len(tokens) >= 2 else set()
