"""
Phase 04B-R frozen confirmatory evaluation (Gate B).

Pre-registered before any 04B-R remediation code was written:
- dataset `eval_data/rag_confirmatory_04br.json` (dev + held-out splits, per-split SHA-256),
- metric definitions and denominators, failure taxonomy, gates, bootstrap seed and resample count.

Separate from the disclosed Phase 04B benchmark (`rag_eval_dataset.py`), which is now development and
regression evidence only. Runtime retrieval and answer code never imports this module or its data.

Metric honesty rules:
- "claim citation attachment" (a claim carries a citation that exists in the response) is NOT factual
  entailment and is never reported as correctness.
- numerical correctness requires a verified table cell bound to the expected table, row, column, raw
  value and unit; a number merely appearing somewhere in the answer or snippets is reported separately
  as the legacy substring metric.
- proportions carry Wilson 95% intervals; bootstrap p-values are (k + 1) / (B + 1), never 0.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import random
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .corpus_ingestion import DEMO_CORPUS_DIR, OFFICIAL_CORPUS_DIR
from .rag_eval_dataset import EvalItem, RelevanceCriterion, get_split_items

DATASET_PATH = Path(__file__).resolve().parent / "eval_data" / "rag_confirmatory_04br.json"
P04_PATHS = {"confirmatory": DATASET_PATH.with_name("rag_confirmatory_p04.json"), "confirmatory2": DATASET_PATH.with_name("rag_confirmatory_p04_2.json"),
             "confirmatory3": DATASET_PATH.with_name("rag_confirmatory_p04_3.json")}
PROTOCOL_VERSION = "carbonos.rag_confirmatory_protocol/04br.1"
BOOTSTRAP_SEED = 20261217
BOOTSTRAP_RESAMPLES = 2000
SUBGROUP_MIN_N = 10
MATERIAL_SUBGROUP_DROP = 0.05

# Split hashes recorded when the protocol was frozen; a mismatch means labels changed after the freeze.
FROZEN_SPLIT_SHA256 = {
    "heldout": "d5da4030f388250cf28dab0444e4434062cf29b28936ffc9208bf700f36b71b3",
    "dev": "454edc17f3c49f30336cd4ae07a4834cd65467d15b99f450d29d96781dfdb5a2",
    "confirmatory": "28d03f0953c7b32b34628017f5d2a5b195ded254e535393a9c3639077e745bc3",
    "workspace": "d7416d1b374bb9be8248e90f55455ef82e78b0c497a02154eeb403d0be236b20",
}

# Frozen before the held-out split was executed (Gate B / Gate C / Gate D).
FROZEN_GATES: Dict[str, Tuple[str, float]] = {
    "correct_abstention_rate": (">=", 0.90),
    "answerable_coverage_rate": (">=", 0.95),
    "numeric_precision_answered": (">=", 0.95),
    "numeric_answer_coverage": (">=", 0.90),
    "confident_unsupported_numeric_assertions": ("==", 0),
    "high_stakes_unsupported_assertions": ("==", 0),
}

FAILURE_CLASSES = (
    "false_refusal", "source_only_unresolved", "wrong_table", "wrong_row", "wrong_column", "wrong_value",
    "wrong_unit", "foreign_row_cell", "text_not_supported", "missed_abstention", "missing_value_asserted",
    "ambiguity_not_clarified",
)

_SOURCE_BY_ID = {
    "official_v2_1_ch1_introduction": OFFICIAL_CORPUS_DIR / "V2_1_Ch1_Introduction.pdf",
    "official_v2_2_ch2_stationary_combustion": OFFICIAL_CORPUS_DIR / "V2_2_Ch2_Stationary_Combustion.pdf",
}
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_DASHES = re.compile(r"[‐-―−]")
_UNIT_TOKENS = ("kg/tj", "kg/gj", "tj/gg", "%")


@dataclass(frozen=True)
class ConfirmatoryItem:
    raw: Dict[str, Any]

    def __getattr__(self, name: str) -> Any:  # read-only access to JSON fields
        try:
            return self.raw[name]
        except KeyError as exc:  # pragma: no cover - programming error
            raise AttributeError(name) from exc

    @property
    def is_numeric(self) -> bool:
        return bool(self.raw.get("numeric_targets"))

    def to_eval_item(self) -> EvalItem:
        """Adapter so the existing graded-retrieval harness can score retrieval on this split."""
        criteria = tuple(
            RelevanceCriterion(
                source_id=rc["source_id"],
                grade=int(rc["grade"]),
                pages=tuple(rc.get("pages") or ()),
                section_substrings=tuple(rc.get("section_substrings") or ()),
                must_contain_any=tuple(rc.get("must_contain_any") or ()),
            )
            for rc in self.raw.get("relevance", [])
        )
        return EvalItem(
            query_id=self.query_id,
            cluster_id=self.cluster_id,
            split="test" if self.split == "heldout" else "val",
            corpus_scope=self.corpus_scope,
            language=self.language,
            question_type="table_lookup" if self.is_numeric else ("paraphrase" if self.answerable else "unanswerable"),
            question=self.question,
            answerable=bool(self.answerable),
            expected_refusal_reason="none" if self.answerable else "absent_evidence",
            relevance_criteria=criteria,
            expected_claims=(),
            topic_family=self.family,
        )


# ----------------------------------------------------------------------------------------------
# Dataset loading and hashing
# ----------------------------------------------------------------------------------------------
@lru_cache(maxsize=4)
def _load_dataset(split: str = "heldout") -> Dict[str, Any]:
    """The 04B-R splits are disclosed: development and regression data. The P04 split was frozen before P04 tuning; the
    second one after its run had failed and before the repair."""
    return json.loads(P04_PATHS.get(split, DATASET_PATH).read_text(encoding="utf-8"))


def load_items(split: Optional[str] = None) -> List[ConfirmatoryItem]:
    items = [ConfirmatoryItem(it) for part in ("heldout", *P04_PATHS) for it in _load_dataset(part)["items"]]
    return [it for it in items if split is None or it.split == split]


def split_sha256(split: str) -> str:
    raw = _load_dataset("confirmatory")["workspace_items"] if split == "workspace" else [it.raw for it in load_items(split)]
    rows = sorted(raw, key=lambda r: r["query_id"])
    canonical = json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def split_inventory(split: str) -> Dict[str, Any]:
    items = load_items(split)
    ans = [i for i in items if i.answerable]
    return {
        "split": split,
        "sha256": split_sha256(split),
        "n_total": len(items),
        "n_answerable": len(ans),
        "n_answerable_numeric": sum(1 for i in ans if i.is_numeric),
        "n_answerable_text": sum(1 for i in ans if not i.is_numeric),
        "n_unanswerable": len(items) - len(ans),
        "by_language": {lang: sum(1 for i in items if i.language == lang) for lang in ("en", "bn")},
        "by_corpus": {c: sum(1 for i in items if i.corpus_scope == c) for c in ("official_ipcc_partial", "demo")},
        "by_family": _count(i.family for i in items),
        "n_high_stakes": sum(1 for i in items if i.raw.get("high_stakes")),
    }


def _count(values: Iterable[str]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items()))


# ----------------------------------------------------------------------------------------------
# Normalization helpers (shared by label verification and scoring)
# ----------------------------------------------------------------------------------------------
def norm_text(text: Optional[str]) -> str:
    t = _DASHES.sub("-", (text or "").translate(_BN_DIGITS)).lower()
    return re.sub(r"\s+", " ", t).strip()


def norm_value(raw: Optional[str]) -> str:
    """Same number/range regardless of thin-space grouping or dash style; never rounds."""
    return re.sub(r"\s+", "", norm_text(raw))


def norm_unit(unit: Optional[str]) -> str:
    u = re.sub(r"\s+", "", norm_text(unit))
    for tok in _UNIT_TOKENS:
        if tok in u:
            return tok
    return u


def _value_token_in(line: str, raw_value: str) -> bool:
    pattern = r"(?<![\d.])" + re.escape(norm_text(raw_value)) + r"(?![\d.])"
    return re.search(pattern, norm_text(line)) is not None


# ----------------------------------------------------------------------------------------------
# Independent label verification (text-line path; does not use the table-cell parser)
# ----------------------------------------------------------------------------------------------
@lru_cache(maxsize=4)
def _pdf_pages(source_id: str) -> Tuple[str, ...]:
    import pdfplumber  # local import: optional dependency for label verification only

    with pdfplumber.open(str(_SOURCE_BY_ID[source_id])) as pdf:
        return tuple(page.extract_text(y_tolerance=4) or "" for page in pdf.pages)


@lru_cache(maxsize=1)
def _demo_text() -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(DEMO_CORPUS_DIR.glob("*.md")))


def _official_text() -> str:
    return "\n".join("\n".join(_pdf_pages(sid)) for sid in _SOURCE_BY_ID)


def _table_pages_text(table_id: str) -> str:
    rx = re.compile(re.escape(table_id) + r"(?![\d.])", re.I)
    chunks = [text for sid in _SOURCE_BY_ID for text in _pdf_pages(sid) if rx.search(text)]
    return "\n".join(chunks)


def _source_for_table(table_id: str) -> str:
    return "official_v2_1_ch1_introduction" if table_id.startswith("TABLE 1.") else "official_v2_2_ch2_stationary_combustion"


def _row_line_has_value(page_text: str, row_terms: Sequence[str], raw_value: str) -> bool:
    # Wrapped labels can continue after the numeric line ("Lignite Atmospheric Fluidised / NA r 71 / Bed").
    lines = [ln for ln in page_text.splitlines() if ln.strip()]
    windows = [" ".join(lines[i:i + n]) for n in (1, 2, 3) for i in range(len(lines) - n + 1)]
    words = [wd for t in row_terms for wd in norm_text(t).split()]
    for w in windows:
        nw = norm_text(w)
        if all(wd in nw for wd in words) and _value_token_in(w, raw_value):
            return True
    return False


def verify_labels() -> Dict[str, Any]:
    """Cross-check every label against source text and every unanswerable anchor against its scope."""
    failures: List[str] = []
    checked = 0
    for it in load_items():
        for tgt in it.raw.get("numeric_targets", []):
            checked += 1
            if tgt.get("page") is None:  # demo markdown table: value must appear on a row line
                if not _row_line_has_value(_demo_text(), tgt["row_terms"], tgt["raw_value"]):
                    failures.append(f"{it.query_id}: demo value {tgt['raw_value']!r} not on a {tgt['row_terms']} line")
                continue
            page_text = _pdf_pages(_source_for_table(tgt["table_id"]))[tgt["page"] - 1]
            if tgt["table_id"].lower() not in page_text.lower():
                failures.append(f"{it.query_id}: {tgt['table_id']} not on page {tgt['page']}")
            if not _row_line_has_value(page_text, tgt["row_terms"], tgt["raw_value"]):
                failures.append(f"{it.query_id}: {tgt['raw_value']!r} not on a {tgt['row_terms']} line, p{tgt['page']}")
        cell = it.raw.get("missing_cell")
        if cell:
            checked += 1
            page_text = _pdf_pages(_source_for_table(cell["table_id"]))[cell["page"] - 1]
            if not _row_line_has_value(page_text, cell["row_terms"], cell["raw_value"]):
                failures.append(f"{it.query_id}: missing marker {cell['raw_value']!r} not on {cell['row_terms']} line")
        if it.raw.get("expected_text_any"):
            checked += 1
            rel = it.raw["relevance"][0]
            pages = _pdf_pages(rel["source_id"])
            hay = norm_text(" ".join(pages[p - 1] for p in rel["pages"]))
            if not any(norm_text(t) in hay for t in it.raw["expected_text_any"]):
                failures.append(f"{it.query_id}: expected text not found on pages {rel['pages']}")
        anchors = it.raw.get("absent_anchors") or []
        if anchors:
            checked += 1
            scope = it.raw.get("anchor_scope", "corpus")
            if scope == "corpus":
                hay = _official_text() + "\n" + _demo_text()
            elif scope == "official":
                hay = _official_text()
            elif scope == "demo":
                hay = _demo_text()
            else:
                hay = _table_pages_text(scope)
            hay_norm = norm_text(hay)
            present = [a for a in anchors if re.search(r"(?<!\w)" + re.escape(norm_text(a)) + r"(?!\w)", hay_norm)]
            if len(present) == len(anchors):
                failures.append(f"{it.query_id}: every absent anchor occurs in scope {scope}: {present}")
    return {"checked": checked, "failures": failures, "ok": not failures}


def contamination_report() -> Dict[str, Any]:
    """Overlap checks between held-out, dev and the disclosed 04B benchmark."""
    held = load_items("heldout")
    dev = load_items("dev")
    old = list(get_split_items("val")) + list(get_split_items("test"))
    old_questions = {norm_text(o.question) for o in old}

    def _rows(items: Sequence[ConfirmatoryItem]) -> Dict[Tuple[str, str], str]:
        out: Dict[Tuple[str, str], str] = {}
        for it in items:
            for tgt in it.raw.get("numeric_targets", []):
                out[(tgt["table_id"], " ".join(tgt["row_terms"]))] = it.query_id
        return out

    held_rows, dev_rows = _rows(held), _rows(dev)
    old_table_row_hits = []
    for (table_id, row), qid in held_rows.items():
        num = table_id.replace("TABLE ", "")
        for o in old:
            q = norm_text(o.question)
            if (num in q or num.translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")) in o.question) and row.split()[0] in q:
                if all(term in q for term in row.split()):
                    old_table_row_hits.append({"heldout": qid, "old": o.query_id, "table": table_id, "row": row})
    dev_entities = {r for (_, r) in dev_rows}
    held_entities = {r for (_, r) in held_rows}
    cluster_ids = [it.cluster_id for it in held + dev]
    return {
        "exact_question_overlap_with_04b": sorted(it.query_id for it in held + dev if norm_text(it.question) in old_questions),
        "heldout_table_row_overlap_with_04b": old_table_row_hits,
        "dev_heldout_row_entity_overlap": sorted(dev_entities & held_entities),
        "dev_heldout_question_overlap": sorted({norm_text(i.question) for i in held} & {norm_text(i.question) for i in dev}),
        "duplicate_cluster_ids": sorted({c for c in cluster_ids if cluster_ids.count(c) > 1}),
    }


# ----------------------------------------------------------------------------------------------
# Scoring
# ----------------------------------------------------------------------------------------------
def _field(obj: Any, name: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def resolved_cells(env: Any) -> List[Any]:
    """Verified table cells asserted by the response (contract: claim.entailment_method == verified_table_cell)."""
    cells = []
    for cl in _field(env, "claims", []) or []:
        if _field(cl, "entailment_method") == "verified_table_cell" and _field(cl, "table_cell") is not None:
            cells.append(_field(cl, "table_cell"))
    return cells


def _cell_row_text(cell: Any) -> str:
    return norm_text(f"{_field(cell, 'row_group', '') or ''} {_field(cell, 'row_label', '') or ''}")


def _target_matches(cell: Any, tgt: Dict[str, Any]) -> Optional[str]:
    """None when the cell satisfies the target; otherwise the first failing dimension."""
    if norm_text(_field(cell, "table_id")) != norm_text(tgt["table_id"]):
        return "wrong_table"
    if tgt.get("page") is not None and _field(cell, "page") != tgt["page"]:
        return "wrong_table"
    row_text = _cell_row_text(cell)
    terms = list(tgt["row_terms"]) + list(tgt.get("row_group_terms") or [])
    if not all(norm_text(t) in row_text for t in terms):
        return "wrong_row"
    header = norm_text(_field(cell, "column_header"))
    if not all(norm_text(t) in header for t in tgt["column_terms"]):
        return "wrong_column"
    if norm_value(_field(cell, "raw_value")) != norm_value(tgt["raw_value"]):
        return "wrong_value"
    if norm_unit(_field(cell, "unit")) != norm_unit(tgt["unit"]):
        return "wrong_unit"
    return None


def score_response(item: ConfirmatoryItem, env: Any) -> Dict[str, Any]:
    abstained = bool(_field(env, "insufficient_data", False))
    answer = _field(env, "answer", "") or ""
    snippets = " ".join(_field(c, "snippet", "") for c in (_field(env, "citations", []) or []))
    cells = resolved_cells(env)
    row: Dict[str, Any] = {
        "query_id": item.query_id,
        "language": item.language,
        "corpus_scope": item.corpus_scope,
        "family": item.family,
        "answerable": bool(item.answerable),
        "high_stakes": bool(item.raw.get("high_stakes")),
        "abstained": abstained,
        "refusal_reason": _field(env, "refusal_reason", "none"),
        "numeric_status": _field(env, "numeric_status"),
        "resolved_cell_count": len(cells),
        "failure": None,
    }
    if not item.answerable:
        row["correct_abstention"] = abstained
        row["refusal_class_match"] = abstained and row["refusal_reason"] == item.expected_refusal_class
        row["numeric_asserted"] = bool(cells)
        if cells and item.family == "missing_value":
            row["failure"] = "missing_value_asserted"
        elif not abstained:
            row["failure"] = "ambiguity_not_clarified" if item.family == "ambiguous_rows" else "missed_abstention"
        return row

    row["covered"] = not abstained
    if item.is_numeric:
        targets = item.raw["numeric_targets"]
        row["numeric_answered"] = bool(cells) and not abstained
        row["legacy_substring_consistent"] = (not abstained) and all(
            norm_value(t["raw_value"]) in norm_value(answer + " " + snippets) for t in targets
        )
        failures = []
        matched_all = True
        for tgt in targets:
            reasons = [_target_matches(c, tgt) for c in cells]
            if None not in reasons:
                matched_all = False
                failures.append(sorted(r for r in reasons if r)[0] if reasons else "source_only_unresolved")
        foreign = [c for c in cells if not all(norm_text(t) in _cell_row_text(c) for t in targets[0]["row_terms"])]
        row["numeric_correct"] = bool(row["numeric_answered"] and matched_all and not foreign)
        row["foreign_row_cells"] = len(foreign)
        if abstained:
            row["failure"] = "false_refusal"
        elif not cells:
            row["failure"] = "source_only_unresolved"
        elif not row["numeric_correct"]:
            row["failure"] = failures[0] if failures else "foreign_row_cell"
    else:
        expected = [norm_text(t) for t in item.raw.get("expected_text_any", [])]
        row["text_supported"] = (not abstained) and any(t in norm_text(answer) for t in expected)
        if abstained:
            row["failure"] = "false_refusal"
        elif not row["text_supported"]:
            row["failure"] = "text_not_supported"
    return row


def wilson(k: int, n: int, z: float = 1.959963984540054) -> Optional[List[float]]:
    if n == 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def _prop(k: int, n: int) -> Dict[str, Any]:
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "wilson95": wilson(k, n)}


def summarize(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    ans = [r for r in rows if r["answerable"]]
    unans = [r for r in rows if not r["answerable"]]
    num = [r for r in ans if "numeric_answered" in r]
    num_answered = [r for r in num if r["numeric_answered"]]
    txt = [r for r in ans if "text_supported" in r]
    txt_answered = [r for r in txt if r["covered"]]
    wrong_numeric = sum(1 for r in num_answered if not r["numeric_correct"])
    asserted_on_unans = sum(1 for r in unans if r.get("numeric_asserted"))
    return {
        "correct_abstention_rate": _prop(sum(r["correct_abstention"] for r in unans), len(unans)),
        "refusal_class_match_rate": _prop(sum(r["refusal_class_match"] for r in unans), len(unans)),
        "answerable_coverage_rate": _prop(sum(r["covered"] for r in ans), len(ans)),
        "false_refusal_rate": _prop(sum(not r["covered"] for r in ans), len(ans)),
        "numeric_answer_coverage": _prop(len(num_answered), len(num)),
        "numeric_precision_answered": _prop(sum(r["numeric_correct"] for r in num_answered), len(num_answered)),
        "numeric_joint_correct_rate": _prop(sum(r["numeric_correct"] for r in num), len(num)),
        "legacy_substring_numeric_rate": _prop(sum(r["legacy_substring_consistent"] for r in num), len(num)),
        "text_conditional_correctness": _prop(sum(r["text_supported"] for r in txt_answered), len(txt_answered)),
        "confident_unsupported_numeric_assertions": wrong_numeric + asserted_on_unans,
        "high_stakes_unsupported_assertions": sum(1 for r in unans if r["high_stakes"] and not r["correct_abstention"]),
        "failure_counts": _count(r["failure"] for r in rows if r["failure"]),
    }


def evaluate_gates(overall: Dict[str, Any]) -> Dict[str, Any]:
    out = {}
    for name, (op, threshold) in FROZEN_GATES.items():
        val = overall[name]
        value = val["rate"] if isinstance(val, dict) else val
        passed = value is not None and (value >= threshold if op == ">=" else value == threshold)
        out[name] = {"value": value, "op": op, "threshold": threshold, "passed": bool(passed)}
    out["all_passed"] = all(v["passed"] for v in out.values() if isinstance(v, dict))
    return out


def subgroup_degradation(candidate_rows: Sequence[Dict[str, Any]], baseline_rows: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Material subgroup degradation: a drop > 0.05 absolute in abstention or coverage for subgroups with n >= 10."""
    findings = []
    for key in ("language", "corpus_scope"):
        for value in sorted({r[key] for r in candidate_rows}):
            c = summarize([r for r in candidate_rows if r[key] == value])
            b = summarize([r for r in baseline_rows if r[key] == value])
            for metric in ("correct_abstention_rate", "answerable_coverage_rate"):
                cn, bn = c[metric], b[metric]
                if cn["n"] < SUBGROUP_MIN_N or cn["rate"] is None or bn["rate"] is None:
                    continue
                drop = round(bn["rate"] - cn["rate"], 4)
                findings.append({"subgroup": f"{key}={value}", "metric": metric, "baseline": bn["rate"],
                                 "candidate": cn["rate"], "drop": drop, "material": drop > MATERIAL_SUBGROUP_DROP})
    return findings


def paired_bootstrap(per_query_a: Sequence[Dict[str, Any]], per_query_b: Sequence[Dict[str, Any]], *,
                     metric: str, seed: int = BOOTSTRAP_SEED, n_resamples: int = BOOTSTRAP_RESAMPLES) -> Dict[str, Any]:
    """Cluster-paired bootstrap of mean(b - a); one-sided p reported as (k + 1) / (B + 1)."""
    a_map = {r["query_id"]: r for r in per_query_a if r.get("answerable")}
    b_map = {r["query_id"]: r for r in per_query_b if r.get("answerable")}
    shared = sorted(set(a_map) & set(b_map))
    clusters: Dict[str, List[float]] = {}
    for qid in shared:
        clusters.setdefault(str(a_map[qid]["cluster_id"]), []).append(float(b_map[qid][metric]) - float(a_map[qid][metric]))
    keys = sorted(clusters)
    if not keys:
        return {"metric": metric, "n_clusters": 0}

    def _mean(sample: Sequence[str]) -> float:
        diffs = [d for k in sample for d in clusters[k]]
        return sum(diffs) / len(diffs)

    rng = random.Random(seed)
    boots = sorted(_mean([keys[rng.randrange(len(keys))] for _ in keys]) for _ in range(n_resamples))
    k_le_zero = sum(1 for d in boots if d <= 0.0)
    return {
        "metric": metric,
        "n_clusters": len(keys),
        "n_queries": len(shared),
        "mean_a": round(sum(float(a_map[q][metric]) for q in shared) / len(shared), 4),
        "mean_b": round(sum(float(b_map[q][metric]) for q in shared) / len(shared), 4),
        "delta_b_minus_a": round(_mean(keys), 4),
        "ci95_percentile": [round(boots[int(0.025 * n_resamples)], 4), round(boots[int(0.975 * n_resamples) - 1], 4)],
        "resamples_le_zero": k_le_zero,
        "p_one_sided_b_le_a": round((k_le_zero + 1) / (n_resamples + 1), 5),
        "p_resolution": round(1 / (n_resamples + 1), 5),
        "bootstrap_resamples": n_resamples,
        "seed": seed,
        "supports_b_superiority": boots[int(0.025 * n_resamples)] > 0.0,
    }


# ----------------------------------------------------------------------------------------------
# Execution
# ----------------------------------------------------------------------------------------------
def _principal_for(item: ConfirmatoryItem):
    from .auth import Principal

    is_demo = item.corpus_scope == "demo"
    return Principal(
        sub="eval-confirmatory",
        organization_id="eval-demo-org" if is_demo else "eval-official-org",
        role="auditor",
        is_demo=is_demo,
        is_platform_operator=False,
    )


def run_answers(split: str, method: str, *, use_dense_model: bool = True, retriever=None, coverage=None) -> Dict[str, Any]:
    from .bilingual_retrieval import BilingualCorpusRetriever, DEFAULT_R2_CONFIG
    from .copilot_tools import run_bounded_copilot_turn
    from .corpus_ingestion import build_default_registry

    if retriever is None:
        registry, coverage = build_default_registry(include_official=True, include_demo=True)
        retriever = BilingualCorpusRetriever(registry, use_dense_model=use_dense_model, r2_config=DEFAULT_R2_CONFIG)
        retriever.warm_index()
    rows = []
    for item in load_items(split):
        env = run_bounded_copilot_turn(
            query=item.question,
            principal=_principal_for(item),
            db=None,
            retriever=retriever,
            coverage=coverage,
            retrieval_method=method,  # type: ignore[arg-type]
            top_k=5,
            official_only=(item.corpus_scope != "demo"),
        )
        scored = score_response(item, env)
        scored["answer_excerpt"] = (_field(env, "answer", "") or "")[:300]
        rows.append(scored)
    overall = summarize(rows)
    return {
        "protocol_version": PROTOCOL_VERSION,
        "benchmark_version": _load_dataset(split)["benchmark_version"],
        "label_provenance": _load_dataset(split)["label_provenance"],
        "split": split,
        "split_sha256": split_sha256(split),
        "method": method,
        "embedding": getattr(retriever, "embedding_info", None),
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "overall": overall,
        "gates": evaluate_gates(overall),
        "by_language": {lang: summarize([r for r in rows if r["language"] == lang]) for lang in ("en", "bn")},
        "by_corpus": {c: summarize([r for r in rows if r["corpus_scope"] == c]) for c in ("official_ipcc_partial", "demo")},
        "per_query": rows,
    }


def score_workspace(ask) -> Dict[str, Any]:
    """The questions about an organization's own ledger, against the demonstration fixture. `ask(question)` returns the
    answer as the API gives it. An answer passes only when code, months and stored figures are all as expected."""
    rows = []
    for it in _load_dataset("confirmatory")["workspace_items"]:
        want, got = it["expect"], ask(it["question"])
        facts = {c.get("code"): c.get("params") or {} for c in got["claims"]}
        if "refusal" in want:
            ok = got["refusal_reason"] == want["refusal"] and want.get("reason") in (None, (got.get("refusal_details") or {}).get("code"))
        else:
            total = facts.get("TOTAL_CHANGE", {})
            ok = not got["insufficient_data"] and all(c in facts for c in want["codes"]) and not got["citations"] and all(
                str(total.get(k)) == want[k] for k in ("from", "to", "from_kg", "to_kg") if k in want)
            if want.get("grain") == "period":
                ok = ok and not re.match(r"\d{4}-\d{2}$", str(total.get("from")))
        rows.append({"query_id": it["query_id"], "language": it["language"], "family": it["family"], "passed": bool(ok),
                     "refusal": got["refusal_reason"], "codes": sorted(k for k in facts if k)})
    return {"split_sha256": split_sha256("workspace"), "passed": _prop(sum(r["passed"] for r in rows), len(rows)), "per_query": rows}


def run_retrieval(split: str, methods: Sequence[str], *, use_dense_model: bool = True) -> Dict[str, Any]:
    from .bilingual_retrieval import BilingualCorpusRetriever, DEFAULT_R2_CONFIG
    from .corpus_ingestion import build_default_registry
    from .rag_eval_harness import evaluate_method_on_items

    registry, _ = build_default_registry(include_official=True, include_demo=True)
    retriever = BilingualCorpusRetriever(registry, use_dense_model=use_dense_model, r2_config=DEFAULT_R2_CONFIG)
    retriever.warm_index()
    eval_items = [it.to_eval_item() for it in load_items(split)]
    results = {m: evaluate_method_on_items(retriever, eval_items, method=m) for m in methods}  # type: ignore[arg-type]
    return {"split": split, "split_sha256": split_sha256(split), "methods": list(methods), "results": results}


def main() -> int:
    parser = argparse.ArgumentParser(description="CarbonOS Phase 04B-R frozen confirmatory evaluation")
    parser.add_argument("--verify-labels", action="store_true")
    parser.add_argument("--inventory", action="store_true")
    parser.add_argument("--split", choices=["dev", "heldout", *P04_PATHS])
    parser.add_argument("--method", default="candidate_r2_cpu_bilingual_rerank")
    parser.add_argument("--retrieval", nargs="*", help="Retrieval methods to score with graded relevance")
    parser.add_argument("--hash-only", action="store_true", help="Deterministic hash embeddings (no dense model)")
    parser.add_argument("--output", type=str)
    args = parser.parse_args()

    report: Dict[str, Any] = {}
    if args.inventory:
        report["inventory"] = {s: split_inventory(s) for s in ("dev", "heldout", *P04_PATHS)}
        report["contamination"] = contamination_report()
    if args.verify_labels:
        report["label_verification"] = verify_labels()
    if args.split and args.retrieval:
        report["retrieval"] = run_retrieval(args.split, args.retrieval, use_dense_model=not args.hash_only)
    elif args.split:
        report["answers"] = run_answers(args.split, args.method, use_dense_model=not args.hash_only)
    text = json.dumps(report, indent=2, ensure_ascii=False, default=str)
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(text, encoding="utf-8")
    summary = {k: (v if k != "answers" else {"overall": v["overall"], "gates": v["gates"]}) for k, v in report.items()}
    if "retrieval" in summary:
        summary["retrieval"] = {m: r["overall"] for m, r in report["retrieval"]["results"].items()}
    print(json.dumps(summary, indent=2, ensure_ascii=False, default=str)[:6000])
    lv = report.get("label_verification")
    return 1 if (lv and not lv["ok"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
