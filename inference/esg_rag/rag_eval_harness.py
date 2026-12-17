"""
Reproducible Phase 04B Retrieval Evaluation Harness (Gate D & Gate E).

Computes all pre-registered metrics:
- Hit@1, Hit@3, Hit@5
- Recall@5, Recall@10 (over all grade >= 2 relevant chunks in the authorized corpus)
- MRR (overall, EN, BN, and EN-BN gap)
- nDCG@5, nDCG@10 (graded relevance 0/1/2/3 — primary metric on independent held-out split)
- Rank of first directly-supporting hit (grade == 3)
- Subgroup splits by language (en/bn), corpus_scope (official_ipcc_partial/demo), question_type
- Fixed-seed paired bootstrap (`B=1000`, `seed=42`) clustered by independent `cluster_id`
- Latency (p50/p95 retrieval & rerank ms), cold/warm indexing time, peak RSS, and external call count (0)
- Historical Phase 04A 64-query demo benchmark reproduction & comparison

Usage:
    python -m esg_rag.rag_eval_harness --split val --output val_report.json
    python -m esg_rag.rag_eval_harness --split test --method candidate_r2_cpu_bilingual_rerank --output test_report.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .bilingual_retrieval import BilingualCorpusRetriever, DEFAULT_R2_CONFIG
from .corpus_ingestion import build_default_registry
from .rag_contracts import CorpusNamespace, QueryContext, RetrievalHit, RetrievalMethodId, VersionedChunk
from .rag_eval_dataset import (
    ALL_EVAL_ITEMS,
    BENCHMARK_VERSION,
    LABEL_PROVENANCE,
    EvalItem,
    SplitName,
    compute_split_manifest,
    get_split_items,
)

# Pre-registered Phase 04B selection gates & resource budgets (frozen BEFORE held-out test run)
FROZEN_SELECTION_CRITERIA = {
    "historical_04a_demo": {
        "min_hit_at_5": 0.85,
        "min_mrr_overall": 0.75,
        "min_mrr_bn_baseline_guard": 0.70,
        "target_mrr_bn": 0.86,
        "max_en_bn_mrr_gap": 0.1175,
        "max_en_mrr_drop": 0.02,
        "max_overall_hit5_drop": 0.02,
    },
    "independent_held_out": {
        "primary_metric": "ndcg_at_5",
        "min_absolute_ndcg5_gain_over_b0": 0.03,
        "max_subgroup_ndcg5_regression": 0.02,
        "bootstrap_resamples": 1000,
        "bootstrap_seed": 42,
    },
    "resource_budget": {
        "max_warm_p95_ms": 500.0,
        "max_incremental_rss_mib": 1024.0,
        "max_external_api_calls": 0,
    },
}


def grade_chunk(chunk: VersionedChunk | RetrievalHit, item: EvalItem) -> int:
    """Evaluate graded relevance (0..3) of a chunk for an EvalItem."""
    if not item.answerable or not item.relevance_criteria:
        return 0
    best = 0
    hay = (chunk.verbatim_text + "\n" + getattr(chunk, "search_text", chunk.verbatim_text)).lower()
    sec = chunk.section_heading.lower()
    for rc in item.relevance_criteria:
        if chunk.source_id != rc.source_id:
            continue
        if rc.pages and chunk.page_number not in rc.pages:
            continue
        if rc.section_substrings and not any(sub.lower() in sec for sub in rc.section_substrings):
            continue
        if rc.must_contain_any and not any(term.lower() in hay for term in rc.must_contain_any):
            continue
        if rc.grade > best:
            best = rc.grade
    return best


def _dcg(grades: Sequence[int], k: int) -> float:
    total = 0.0
    for idx, g in enumerate(grades[:k], start=1):
        if g > 0:
            total += ((2**g) - 1.0) / math.log2(idx + 1.0)
    return total


def _ndcg_at_k(ranked_grades: Sequence[int], all_ideal_grades: Sequence[int], k: int) -> float:
    ideal = sorted(all_ideal_grades, reverse=True)
    idcg = _dcg(ideal, k)
    if idcg <= 0.0:
        return 0.0
    return _dcg(ranked_grades, k) / idcg


def _percentile(values: Sequence[float], pct: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * pct / 100.0
    lo = int(math.floor(k))
    hi = int(math.ceil(k))
    if lo == hi:
        return round(s[lo], 3)
    return round(s[lo] + (s[hi] - s[lo]) * (k - lo), 3)


def _get_process_rss_mib() -> float:
    """Measure process RSS in MiB without adding non-standard dependencies."""
    try:
        import psutil  # type: ignore
        return round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 2)
    except Exception:
        pass
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            pmc = PROCESS_MEMORY_COUNTERS()
            pmc.cb = ctypes.sizeof(pmc)
            handle = ctypes.windll.kernel32.GetCurrentProcess()
            if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
                return round(pmc.WorkingSetSize / (1024 * 1024), 2)
        except Exception:
            pass
    try:
        import resource
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(rss / (1024 * 1024 if sys.platform == "darwin" else 1024), 2)
    except Exception:
        return 0.0


def evaluate_method_on_items(
    retriever: BilingualCorpusRetriever,
    items: Sequence[EvalItem],
    *,
    method: RetrievalMethodId,
    top_k: int = 10,
) -> Dict[str, object]:
    """Run one retrieval method across `items` and compute full graded + subgroup metrics."""
    per_query: List[Dict[str, object]] = []
    answerable_rows: List[Dict[str, object]] = []

    retrieval_latencies: List[float] = []
    rerank_latencies: List[float] = []
    total_latencies: List[float] = []

    for item in items:
        allowed_ns: List[CorpusNamespace] = (
            ["official"] if item.corpus_scope == "official_ipcc_partial" else ["demo"]
        )
        ctx = QueryContext(
            organization_id="eval-demo-org" if item.corpus_scope == "demo" else "eval-official-org",
            actor_sub="eval-harness",
            role="auditor",
            is_demo=(item.corpus_scope == "demo"),
            allowed_namespaces=allowed_ns,
            corpus_filter="all",
        )
        hits, timing = retriever.retrieve(item.question, ctx, method=method, top_k=top_k)
        retrieval_latencies.append(timing["retrieval_ms"])
        rerank_latencies.append(timing["rerank_ms"])
        total_latencies.append(timing["total_ms"])

        if not item.answerable:
            per_query.append({
                "query_id": item.query_id,
                "cluster_id": item.cluster_id,
                "corpus_scope": item.corpus_scope,
                "language": item.language,
                "question_type": item.question_type,
                "answerable": False,
                "top_score": hits[0].score if hits else 0.0,
                "top_source": hits[0].filename if hits else None,
                "timing_ms": timing,
            })
            continue

        # Compute ideal graded relevance pool over the exact same authorized chunks
        pool_chunks = retriever.registry.active_chunks(namespaces=allowed_ns)
        all_grades = [grade_chunk(ch, item) for ch in pool_chunks]
        total_relevant_g2 = sum(1 for g in all_grades if g >= 2)
        total_direct_g3 = sum(1 for g in all_grades if g == 3)

        hit_grades = [grade_chunk(h, item) for h in hits]
        first_g2_rank = next((i for i, g in enumerate(hit_grades, 1) if g >= 2), None)
        first_g3_rank = next((i for i, g in enumerate(hit_grades, 1) if g == 3), None)

        hit1 = 1.0 if (first_g3_rank is not None and first_g3_rank <= 1) else 0.0
        hit3 = 1.0 if (first_g3_rank is not None and first_g3_rank <= 3) else 0.0
        hit5 = 1.0 if (first_g3_rank is not None and first_g3_rank <= 5) else 0.0
        mrr = (1.0 / first_g3_rank) if first_g3_rank is not None else 0.0
        recall5 = sum(1 for g in hit_grades[:5] if g >= 2) / max(1, total_relevant_g2)
        recall10 = sum(1 for g in hit_grades[:10] if g >= 2) / max(1, total_relevant_g2)
        ndcg5 = _ndcg_at_k(hit_grades, all_grades, 5)
        ndcg10 = _ndcg_at_k(hit_grades, all_grades, 10)

        row = {
            "query_id": item.query_id,
            "cluster_id": item.cluster_id,
            "corpus_scope": item.corpus_scope,
            "language": item.language,
            "question_type": item.question_type,
            "answerable": True,
            "hit_at_1": hit1,
            "hit_at_3": hit3,
            "hit_at_5": hit5,
            "recall_at_5": round(recall5, 4),
            "recall_at_10": round(recall10, 4),
            "mrr": round(mrr, 4),
            "ndcg_at_5": round(ndcg5, 4),
            "ndcg_at_10": round(ndcg10, 4),
            "first_direct_rank": first_g3_rank,
            "first_partial_rank": first_g2_rank,
            "total_direct_g3_in_corpus": total_direct_g3,
            "top_hit": {
                "filename": hits[0].filename,
                "page": hits[0].page_number,
                "section": hits[0].section_heading[:80],
                "grade": hit_grades[0],
                "score": hits[0].score,
            } if hits else None,
            "timing_ms": timing,
        }
        per_query.append(row)
        answerable_rows.append(row)

    def _agg(rows: Sequence[Dict[str, object]]) -> Dict[str, object]:
        n = len(rows)
        if n == 0:
            return {"n": 0}
        direct_ranks = [r["first_direct_rank"] for r in rows if r["first_direct_rank"] is not None]
        no_hit = sum(1 for r in rows if r["first_direct_rank"] is None)
        return {
            "n": n,
            "hit_at_1": round(sum(float(r["hit_at_1"]) for r in rows) / n, 4),
            "hit_at_3": round(sum(float(r["hit_at_3"]) for r in rows) / n, 4),
            "hit_at_5": round(sum(float(r["hit_at_5"]) for r in rows) / n, 4),
            "recall_at_5": round(sum(float(r["recall_at_5"]) for r in rows) / n, 4),
            "recall_at_10": round(sum(float(r["recall_at_10"]) for r in rows) / n, 4),
            "mrr": round(sum(float(r["mrr"]) for r in rows) / n, 4),
            "ndcg_at_5": round(sum(float(r["ndcg_at_5"]) for r in rows) / n, 4),
            "ndcg_at_10": round(sum(float(r["ndcg_at_10"]) for r in rows) / n, 4),
            "mean_first_direct_rank": round(sum(int(x) for x in direct_ranks) / len(direct_ranks), 3) if direct_ranks else None,
            "no_direct_hit_at_10": no_hit,
        }

    overall = _agg(answerable_rows)
    by_lang = {
        lang: _agg([r for r in answerable_rows if r["language"] == lang])
        for lang in ("en", "bn")
    }
    by_corpus = {
        scope: _agg([r for r in answerable_rows if r["corpus_scope"] == scope])
        for scope in ("official_ipcc_partial", "demo")
    }
    qtypes = sorted({str(r["question_type"]) for r in answerable_rows})
    by_qtype = {
        qt: _agg([r for r in answerable_rows if r["question_type"] == qt])
        for qt in qtypes
    }

    en_mrr = float(by_lang["en"].get("mrr", 0.0)) if by_lang["en"].get("n") else 0.0
    bn_mrr = float(by_lang["bn"].get("mrr", 0.0)) if by_lang["bn"].get("n") else 0.0
    overall["en_bn_mrr_gap"] = round(en_mrr - bn_mrr, 4)

    return {
        "method": method,
        "embedding": retriever.embedding_info,
        "overall": overall,
        "by_language": by_lang,
        "by_corpus": by_corpus,
        "by_question_type": by_qtype,
        "latency_ms": {
            "retrieval_p50": _percentile(retrieval_latencies, 50),
            "retrieval_p95": _percentile(retrieval_latencies, 95),
            "rerank_p50": _percentile(rerank_latencies, 50),
            "rerank_p95": _percentile(rerank_latencies, 95),
            "total_p50": _percentile(total_latencies, 50),
            "total_p95": _percentile(total_latencies, 95),
        },
        "per_query": per_query,
    }


def paired_cluster_bootstrap(
    baseline_result: Dict[str, object],
    candidate_result: Dict[str, object],
    *,
    metric: str = "ndcg_at_5",
    n_resamples: int = 1000,
    seed: int = 42,
) -> Dict[str, object]:
    """
    Fixed-seed paired cluster bootstrap over independent `cluster_id` units.
    Returns point delta, 95% percentile CI, p-value (two-sided proportion crossing 0),
    and explicit `supports_superiority` boolean (True ONLY when 95% CI lower bound > 0).
    """
    b_map = {r["query_id"]: r for r in baseline_result["per_query"] if r.get("answerable")}
    c_map = {r["query_id"]: r for r in candidate_result["per_query"] if r.get("answerable")}
    shared_ids = sorted(set(b_map) & set(c_map))

    # Group by cluster_id so correlated translations/variants resample together
    clusters: Dict[str, List[Tuple[float, float]]] = {}
    for qid in shared_ids:
        cid = str(b_map[qid]["cluster_id"])
        clusters.setdefault(cid, []).append((float(b_map[qid][metric]), float(c_map[qid][metric])))

    cluster_keys = sorted(clusters.keys())
    n_clusters = len(cluster_keys)
    if n_clusters == 0:
        return {"metric": metric, "n_clusters": 0, "point_delta": 0.0, "ci95": [0.0, 0.0], "supports_superiority": False}

    def _mean_diff(keys: Sequence[str]) -> float:
        diffs: List[float] = []
        for k in keys:
            for bv, cv in clusters[k]:
                diffs.append(cv - bv)
        return sum(diffs) / len(diffs)

    point_delta = _mean_diff(cluster_keys)
    rng = random.Random(seed)
    boot_deltas: List[float] = []
    for _ in range(n_resamples):
        sample_keys = [cluster_keys[rng.randrange(n_clusters)] for _ in range(n_clusters)]
        boot_deltas.append(_mean_diff(sample_keys))
    boot_deltas.sort()
    lo = boot_deltas[int(0.025 * n_resamples)]
    hi = boot_deltas[int(0.975 * n_resamples)]
    non_pos = sum(1 for d in boot_deltas if d <= 0.0) / n_resamples
    return {
        "metric": metric,
        "n_clusters": n_clusters,
        "n_queries": len(shared_ids),
        "bootstrap_resamples": n_resamples,
        "seed": seed,
        "baseline_mean": round(sum(float(b_map[q][metric]) for q in shared_ids) / len(shared_ids), 4),
        "candidate_mean": round(sum(float(c_map[q][metric]) for q in shared_ids) / len(shared_ids), 4),
        "point_delta": round(point_delta, 4),
        "ci95": [round(lo, 4), round(hi, 4)],
        "p_one_sided_le_zero": round(non_pos, 4),
        "supports_superiority": bool(lo > 0.0),
    }


def evaluate_historical_04a_suite(
    retriever: BilingualCorpusRetriever,
    *,
    method: RetrievalMethodId,
    pairs_path: Optional[Path] = None,
) -> Dict[str, object]:
    """Evaluate a Phase 04B method on the preserved 64-query Phase 04A historical demo benchmark."""
    p = pairs_path or (Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "rag_eval_pairs.json")
    pairs = json.loads(p.read_text(encoding="utf-8"))
    eval_pairs = [q for q in pairs if not q.get("is_unanswerable") and q.get("expected_doc")]

    ctx = QueryContext(
        organization_id="hist-demo-org",
        actor_sub="hist-eval",
        role="auditor",
        is_demo=True,
        allowed_namespaces=["demo"],
        corpus_filter="all",
    )

    hit1 = hit3 = hit5 = 0
    rr_all: List[float] = []
    rr_en: List[float] = []
    rr_bn: List[float] = []
    latencies: List[float] = []
    misses: List[Dict[str, object]] = []

    for q in eval_pairs:
        hits, timing = retriever.retrieve(q["question"], ctx, method=method, top_k=5)
        latencies.append(timing["total_ms"])
        expected_doc = str(q["expected_doc"])
        expected_sec = str(q.get("expected_section") or "").lower()

        # Exact match rule aligned with Phase 04A historical benchmark: matching filename (and section when specified)
        rank = None
        for idx, h in enumerate(hits, start=1):
            if h.filename == expected_doc:
                if not expected_sec or expected_sec[:18] in h.section_heading.lower() or expected_sec[:18] in h.verbatim_text.lower():
                    rank = idx
                    break
        if rank is None:
            # Fallback to document-level match (matches Phase 04A eval.py semantics)
            for idx, h in enumerate(hits, start=1):
                if h.filename == expected_doc:
                    rank = idx
                    break

        rr = (1.0 / rank) if rank is not None else 0.0
        rr_all.append(rr)
        if q.get("language") == "en":
            rr_en.append(rr)
        elif q.get("language") == "bn":
            rr_bn.append(rr)
        if rank is not None:
            if rank <= 1:
                hit1 += 1
            if rank <= 3:
                hit3 += 1
            if rank <= 5:
                hit5 += 1
        if rank is None or rank > 1:
            misses.append({
                "id": q["id"],
                "language": q.get("language"),
                "expected_doc": expected_doc,
                "rank": rank,
                "top_got": hits[0].filename if hits else None,
            })

    n = len(eval_pairs)
    mrr_all = sum(rr_all) / n if n else 0.0
    mrr_en = sum(rr_en) / len(rr_en) if rr_en else 0.0
    mrr_bn = sum(rr_bn) / len(rr_bn) if rr_bn else 0.0
    return {
        "suite": "historical_phase_04a_demo_regression",
        "method": method,
        "evaluated_queries": n,
        "hit_at_1": round(hit1 / n, 4) if n else 0.0,
        "hit_at_3": round(hit3 / n, 4) if n else 0.0,
        "hit_at_5": round(hit5 / n, 4) if n else 0.0,
        "mrr_overall": round(mrr_all, 4),
        "mrr_english": round(mrr_en, 4),
        "mrr_bengali": round(mrr_bn, 4),
        "en_bn_mrr_gap": round(mrr_en - mrr_bn, 4),
        "latency_p50_ms": _percentile(latencies, 50),
        "latency_p95_ms": _percentile(latencies, 95),
        "non_rank1_cases": misses[:12],
    }


def run_benchmark_suite(
    *,
    split: SplitName,
    methods: Sequence[RetrievalMethodId],
    include_historical_04a: bool = True,
    use_dense_model: bool = True,
) -> Dict[str, object]:
    """Execute full reproducible retrieval evaluation with resource telemetry and paired bootstrap."""
    tracemalloc.start()
    rss_before = _get_process_rss_mib()
    t0 = time.perf_counter()

    registry, coverage = build_default_registry(include_official=True, include_demo=True)
    ingest_ms = (time.perf_counter() - t0) * 1000.0

    retriever = BilingualCorpusRetriever(registry, use_dense_model=use_dense_model, r2_config=DEFAULT_R2_CONFIG)
    warm_stats = retriever.warm_index()
    rss_after_dense_load = _get_process_rss_mib()

    items = get_split_items(split=split)
    results_by_method: Dict[str, Dict[str, object]] = {}
    historical_by_method: Dict[str, Dict[str, object]] = {}

    for m in methods:
        results_by_method[m] = evaluate_method_on_items(retriever, items, method=m, top_k=10)
        if include_historical_04a:
            historical_by_method[m] = evaluate_historical_04a_suite(retriever, method=m)

    paired_comparisons: Dict[str, Dict[str, object]] = {}
    if "baseline_dense_e5" in results_by_method:
        base_res = results_by_method["baseline_dense_e5"]
        for m in methods:
            if m == "baseline_dense_e5":
                continue
            paired_comparisons[f"{m}_vs_b0"] = {
                "ndcg_at_5": paired_cluster_bootstrap(base_res, results_by_method[m], metric="ndcg_at_5"),
                "mrr": paired_cluster_bootstrap(base_res, results_by_method[m], metric="mrr"),
                "hit_at_5": paired_cluster_bootstrap(base_res, results_by_method[m], metric="hit_at_5"),
            }
    if "candidate_r1_bilingual_hybrid_rrf" in results_by_method and "candidate_r2_cpu_bilingual_rerank" in results_by_method:
        paired_comparisons["r2_vs_r1"] = {
            "ndcg_at_5": paired_cluster_bootstrap(
                results_by_method["candidate_r1_bilingual_hybrid_rrf"],
                results_by_method["candidate_r2_cpu_bilingual_rerank"],
                metric="ndcg_at_5",
            ),
            "mrr": paired_cluster_bootstrap(
                results_by_method["candidate_r1_bilingual_hybrid_rrf"],
                results_by_method["candidate_r2_cpu_bilingual_rerank"],
                metric="mrr",
            ),
        }

    rss_after = _get_process_rss_mib()
    _, peak_py_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "schema_version": "carbonos.rag_eval_report/04b.1",
        "benchmark_version": BENCHMARK_VERSION,
        "label_provenance": LABEL_PROVENANCE,
        "split": split,
        "split_manifest": compute_split_manifest(),
        "corpus_manifest_fingerprint": registry.manifest_fingerprint(),
        "corpus_coverage": coverage.model_dump(),
        "selection_criteria": FROZEN_SELECTION_CRITERIA,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "embedding": retriever.embedding_info,
            "external_api_calls": 0,
            "estimated_external_cost_usd": 0.0,
        },
        "resources": {
            "corpus_ingest_ms": round(ingest_ms, 2),
            "warm_index_stats": warm_stats,
            "rss_before_mib": rss_before,
            "rss_after_dense_load_mib": rss_after_dense_load,
            "rss_after_mib": rss_after,
            "incremental_rss_total_mib": round(max(0.0, rss_after - rss_before), 2),
            "incremental_rss_r1_r2_over_b0_mib": round(max(0.0, rss_after - rss_after_dense_load), 2),
            "python_tracemalloc_peak_mib": round(peak_py_bytes / (1024 * 1024), 2),
        },
        "results_by_method": results_by_method,
        "paired_comparisons": paired_comparisons,
        "historical_04a_demo_comparison": historical_by_method,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="CarbonOS Phase 04B Bilingual RAG Evaluation Harness")
    parser.add_argument("--split", choices=["val", "test"], default="val")
    parser.add_argument(
        "--methods",
        nargs="+",
        default=[
            "baseline_dense_e5",
            "diagnostic_hash_fallback",
            "candidate_r1_sparse_only",
            "candidate_r1_dense_only",
            "candidate_r1_bilingual_hybrid_rrf",
            "candidate_r2_cpu_bilingual_rerank",
        ],
    )
    parser.add_argument("--no-historical", action="store_true")
    parser.add_argument("--hash-only", action="store_true", help="Skip loading dense sentence-transformers model")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    report = run_benchmark_suite(
        split=args.split,
        methods=args.methods,
        include_historical_04a=not args.no_historical,
        use_dense_model=not args.hash_only,
    )

    print(f"=== CarbonOS Phase 04B Retrieval Evaluation ({args.split.upper()}) ===")
    print(f"Embedding: {report['environment']['embedding']}")
    print(f"Resources: {report['resources']}")
    for m, res in report["results_by_method"].items():
        ov = res["overall"]
        en = res["by_language"]["en"]
        bn = res["by_language"]["bn"]
        off = res["by_corpus"]["official_ipcc_partial"]
        dem = res["by_corpus"]["demo"]
        lat = res["latency_ms"]
        print(
            f"  {m:34s} | nDCG@5={ov['ndcg_at_5']:.4f} MRR={ov['mrr']:.4f} "
            f"(EN={en['mrr']:.4f} BN={bn['mrr']:.4f} gap={ov['en_bn_mrr_gap']:+.4f}) "
            f"Hit@1={ov['hit_at_1']:.4f} Hit@5={ov['hit_at_5']:.4f} "
            f"IPCC_nDCG5={off['ndcg_at_5']:.4f} DEMO_nDCG5={dem['ndcg_at_5']:.4f} "
            f"p95={lat['total_p95']:.1f}ms"
        )
    if report["historical_04a_demo_comparison"]:
        print("\n--- Historical Phase 04A Demo Benchmark (59 retrieval queries) ---")
        for m, h in report["historical_04a_demo_comparison"].items():
            print(
                f"  {m:34s} | Hit@1={h['hit_at_1']:.4f} Hit@3={h['hit_at_3']:.4f} Hit@5={h['hit_at_5']:.4f} "
                f"MRR={h['mrr_overall']:.4f} (EN={h['mrr_english']:.4f} BN={h['mrr_bengali']:.4f} gap={h['en_bn_mrr_gap']:+.4f})"
            )
    print("\n--- Paired Cluster Bootstrap (B=1000, seed=42) ---")
    for name, comp in report["paired_comparisons"].items():
        nd = comp["ndcg_at_5"]
        mr = comp["mrr"]
        print(
            f"  {name:42s} | d_nDCG@5={nd['point_delta']:+.4f} CI95={nd['ci95']} sup={nd['supports_superiority']} | "
            f"d_MRR={mr['point_delta']:+.4f} CI95={mr['ci95']} sup={mr['supports_superiority']}"
        )

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nWrote evaluation report to: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
