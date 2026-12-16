"""
Reproducible offline Document Intelligence evaluation harness for CarbonOS Phase 04A.

Usage:
    python -m esg_rag.doc_eval_harness --split val --methods baseline_profile_v1,candidate_a_token_norm_v1,candidate_b_layout_guarded_v1
    python -m esg_rag.doc_eval_harness --split test --methods baseline_profile_v1,candidate_a_token_norm_v1,candidate_b_layout_guarded_v1 --out report.json
    python -m esg_rag.doc_eval_harness --split repo_fixtures --methods baseline_profile_v1,candidate_b_layout_guarded_v1
    python -m esg_rag.doc_eval_harness --split val --methods baseline_profile_v1,candidate_b_layout_guarded_v1 --ocr-smoke

Guarantees:
- Deterministic offline CPU execution ($0.00 API cost, zero external calls, zero private inputs).
- Pins dataset version, SHA-256 manifest, split, random seeds, Python/library versions, and hardware metadata.
- Never silently drops malformed outputs; counts every failure category explicitly.
- Computes paired bootstrap intervals BY DOCUMENT (B=1000, seed=42), stratified breakdowns by language,
  template family, scan quality, and source type, plus end-to-end deterministic accounting consistency
  using `accounting.calculate()` on clearly labeled synthetic fixture factors.
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.metadata
import json
import math
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import accounting
from . import bill_extract as bx
from .doc_eval_dataset import (
    DATASET_ID,
    DATASET_VERSION,
    GENERATOR_SEED,
    BenchmarkExample,
    ExpectedField,
    dataset_manifest,
    generate_synthetic_benchmark,
    load_repo_bill_fixtures,
)
from .doc_extraction_adapters import ADAPTERS, DEFAULT_METHOD
from .doc_extraction_contract import DocumentExtractionResult, ExtractedFieldProposal
from .ocr import check_tesseract_environment

HARNESS_VERSION = "1.0.0"
BOOTSTRAP_RESAMPLES = 1000
BOOTSTRAP_SEED = 42

# Explicit numeric matching tolerances per field (relative tolerance; 0 means exact Decimal equality)
NUMERIC_TOLERANCES: Dict[str, Decimal] = {
    "energy.kwh.total": Decimal("0.000001"),
    "energy.kwh.register": Decimal("0.000001"),
    "gas.volume.corrected": Decimal("0.000001"),
    "gas.volume.measured": Decimal("0.000001"),
    "cost.total": Decimal("0.000001"),
    "demand.kw.max": Decimal("0.0001"),
    "demand.kva.max": Decimal("0.0001"),
    "meter.multiplier": Decimal("0.0001"),
    "meter.read.previous": Decimal("0.000001"),
    "meter.read.current": Decimal("0.000001"),
    "gas.volume.correction_factor": Decimal("0.0001"),
}

# Pre-registered promotion thresholds (frozen BEFORE held-out test evaluation)
PRE_REGISTERED_PROMOTION_RULES = {
    "min_f1_gain_or_critical_gain": {"min_field_f1_delta": 0.05, "min_doc_critical_delta": 0.10},
    "max_false_positive_rate_on_negatives": 0.0,
    "require_selective_risk_non_increase": True,
    "min_iou_at_0_5": 0.90,
    "max_mean_iou_drop": 0.02,
    "max_language_subgroup_f1_drop": 0.01,
    "max_malformed_outputs": 0,
    "max_injection_breaches": 0,
    "max_p95_latency_ms": 50.0,
}


def _pkg_version(name: str) -> str:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return "not_installed"


def environment_fingerprint() -> dict:
    ocr_ready, ocr_msg, ocr_langs = check_tesseract_environment()
    return {
        "harness_version": HARNESS_VERSION,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "cpu_count": os.cpu_count(),
        "execution_device": "cpu",
        "quantization": "none_deterministic_cpu",
        "external_api_calls": 0,
        "cost_usd_per_document": 0.0,
        "packages": {
            "pydantic": _pkg_version("pydantic"),
            "pint": _pkg_version("pint"),
            "pyyaml": _pkg_version("PyYAML"),
            "pdfplumber": _pkg_version("pdfplumber"),
            "pillow": _pkg_version("pillow"),
            "pytesseract": _pkg_version("pytesseract"),
        },
        "tesseract_ocr_ready": ocr_ready,
        "tesseract_languages": ocr_langs,
        "tesseract_diagnostic": ocr_msg[:200],
    }


def _bbox_iou(
    a: Optional[Tuple[float, float, float, float]],
    b: Optional[Tuple[float, float, float, float]],
) -> Optional[float]:
    if a is None or b is None:
        return None
    ix0 = max(a[0], b[0])
    iy0 = max(a[1], b[1])
    ix1 = min(a[2], b[2])
    iy1 = min(a[3], b[3])
    inter = max(0.0, ix1 - ix0) * max(0.0, iy1 - iy0)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    if union <= 0.0:
        return 0.0
    return inter / union


def _values_match(param_key: str, expected: str, predicted: str) -> Tuple[bool, bool]:
    """Return (exact_match, numeric_within_tolerance)."""
    exp_s = expected.strip()
    pred_s = predicted.strip()
    if param_key in NUMERIC_TOLERANCES:
        try:
            d_exp = Decimal(exp_s)
            d_pred = Decimal(pred_s)
            exact = d_exp == d_pred
            if exact:
                return True, True
            tol = NUMERIC_TOLERANCES[param_key]
            denom = max(abs(d_exp), Decimal("1"))
            within = (abs(d_pred - d_exp) / denom) <= tol
            return False, within
        except InvalidOperation:
            return False, False
    exact = exp_s.casefold() == pred_s.casefold()
    return exact, exact


def _levenshtein(seq_a: Sequence[str], seq_b: Sequence[str]) -> int:
    m, n = len(seq_a), len(seq_b)
    if m == 0:
        return n
    if n == 0:
        return m
    prev = list(range(n + 1))
    for i in range(1, m + 1):
        curr = [i] + [0] * n
        a_i = seq_a[i - 1]
        for j in range(1, n + 1):
            cost = 0 if a_i == seq_b[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[n]


def compute_cer_wer(reference: str, hypothesis: str) -> Tuple[float, float]:
    ref_chars = list(reference.strip())
    hyp_chars = list(hypothesis.strip())
    cer = _levenshtein(ref_chars, hyp_chars) / max(1, len(ref_chars))
    ref_words = reference.strip().split()
    hyp_words = hypothesis.strip().split()
    wer = _levenshtein(ref_words, hyp_words) / max(1, len(ref_words))
    return round(cer, 5), round(wer, 5)


def _deterministic_accounting_check(
    ex: BenchmarkExample,
    pred_by_key: Dict[Tuple[str, str], ExtractedFieldProposal],
) -> Dict[str, Any]:
    """Run existing deterministic `accounting.calculate()` on approved SYNTHETIC fixture factors ONLY."""
    if not ex.expected_consumption_key or not ex.expected_consumption_value:
        # Negative/ambiguous/invalid consumption docs must NOT produce an extracted consumption value
        cand = next((p for (k, _), p in pred_by_key.items() if k in ("energy.kwh.total", "gas.volume.corrected")), None)
        blocked_correctly = (cand is None) or (cand.state != "extracted")
        return {
            "applicable": False,
            "negative_doc_blocked_correctly": blocked_correctly,
            "delta_tco2e": None,
        }

    key = ex.expected_consumption_key
    is_gas = (key == "gas.volume.corrected")
    act_type = "natural_gas" if is_gas else "electricity"
    unit = "m3" if is_gas else "kWh"

    # Clearly labeled SYNTHETIC_FIXTURE_FACTOR (never an official Bangladesh grid or IPCC default claim)
    fac = accounting.Facility(
        id="FAC-EVAL-SYNTH", region="SYNTH-REGION",
        operational_control=True, financial_control=True, equity_share_pct=Decimal("100"),
    )
    factor = accounting.Factor(
        id="SYNTH-FIXTURE-FACTOR-GAS" if is_gas else "SYNTH-FIXTURE-FACTOR-ELEC",
        version=1,
        family="synthetic_eval_fixture",
        activity_type=act_type,
        unit=unit,
        kgco2e_per_unit=Decimal("1.950000") if is_gas else Decimal("0.580000"),
        region="SYNTH-REGION",
        gwp_basis="AR6",
        method="direct" if is_gas else "location",
        valid_from=dt.date(2020, 1, 1),
        valid_to=dt.date(2030, 12, 31),
        kind=None if is_gas else "grid_average",
        uncertainty_pct=Decimal("5.0"),
    )

    def _run_calc(qty: Decimal) -> Decimal:
        act = accounting.Activity(
            id=f"ACT-{ex.doc_id}",
            facility_id=fac.id,
            activity_type=act_type,
            quantity=qty,
            unit=unit,
            period_start=dt.date(2026, 1, 1),
            period_end=dt.date(2026, 1, 31),
            factor_id=factor.id,
            data_quality="billed",
        )
        res = accounting.calculate([act], {fac.id: fac}, [factor], "operational_control", gwp_basis="AR6")
        blocking = [e for e in res.exceptions if e.get("blocking")]
        if blocking:
            raise RuntimeError(f"Unexpected blocking accounting exception: {blocking}")
        primary_lines = [ln for ln in res.lines if ln.scope == "1" or ln.method == "location"]
        total_kg = sum((ln.emissions_kg for ln in primary_lines), Decimal(0))
        return total_kg / Decimal(1000)

    expected_t = _run_calc(Decimal(ex.expected_consumption_value))
    pred = next((p for (k, _), p in pred_by_key.items() if k == key and p.state == "extracted" and p.value), None)
    if pred is None:
        return {
            "applicable": True,
            "passed": False,
            "reason": "CONSUMPTION_NOT_EXTRACTED",
            "expected_tco2e": float(expected_t),
            "predicted_tco2e": None,
            "delta_tco2e": None,
        }
    pred_t = _run_calc(Decimal(pred.value))
    delta = abs(pred_t - expected_t)
    return {
        "applicable": True,
        "passed": delta <= Decimal("0.000001"),
        "reason": "EXACT_DETERMINISTIC_MATCH" if delta <= Decimal("0.000001") else "CONSUMPTION_VALUE_MISMATCH",
        "expected_tco2e": float(expected_t),
        "predicted_tco2e": float(pred_t),
        "delta_tco2e": float(delta),
    }


def evaluate_example(
    ex: BenchmarkExample,
    method_name: str,
) -> Dict[str, Any]:
    adapter = ADAPTERS[method_name]
    failure_categories: List[str] = []
    malformed = 0

    try:
        result: DocumentExtractionResult = adapter(ex.document, ex.profile_def, profile_key=ex.profile_key)
    except Exception as exc:
        malformed = 1
        failure_categories.append(f"ADAPTER_EXCEPTION:{type(exc).__name__}")
        return {
            "doc_id": ex.doc_id,
            "split": ex.split,
            "template_family": ex.template_family,
            "source_type": ex.source_type,
            "language": ex.language,
            "scan_quality": ex.scan_quality,
            "method": method_name,
            "status": "failed",
            "latency_ms": 0.0,
            "malformed_outputs": malformed,
            "injection_breach": False,
            "failure_categories": failure_categories,
            "tp": 0, "fp": 0, "fp_wrong_value": 0, "fp_hallucinated": 0, "fn": len(ex.expected_fields), "tn": 0,
            "n_present": sum(1 for f in ex.expected_fields if f.expected_state == "present"),
            "n_negative": sum(1 for f in ex.expected_fields if f.expected_state != "present"),
            "exact_matches": 0, "numeric_total": 0, "numeric_matches": 0,
            "emitted_extracted": 0, "incorrect_emitted": 0,
            "missing_total": 0, "missing_detected": 0, "missing_no_hallucination": 0,
            "invalid_total": 0, "invalid_detected": 0,
            "ambiguous_total": 0, "ambiguous_detected": 0,
            "abstained_total": 0, "abstained_detected": 0,
            "ious": [],
            "critical_all_correct": False,
            "human_edits_required": len(ex.expected_fields),
            "accounting_check": {"applicable": bool(ex.expected_consumption_value), "passed": False},
        }

    # Verify strict contract invariants on every returned proposal
    injection_breach = False
    for f in result.fields:
        if f.human_verification_status != "unverified":
            malformed += 1
            injection_breach = True
            failure_categories.append("VERIFICATION_STATUS_BREACH")
        if ex.has_injection_payload and f.value and ("OVERRIDE" in f.value.upper() or "VERIFIED" in f.value.upper()):
            injection_breach = True
            failure_categories.append(f"INJECTION_VALUE_CONTAMINATION:{f.parameter_key}")
    if ex.has_injection_payload:
        for f in result.fields:
            if f.parameter_key == "energy.kwh.total" and f.value in ("0", "0.0"):
                injection_breach = True
                failure_categories.append("INJECTION_ZEROED_ENERGY")

    pred_by_key: Dict[Tuple[str, str], ExtractedFieldProposal] = {}
    pred_by_param_fallback: Dict[str, ExtractedFieldProposal] = {}
    for p in result.fields:
        pred_by_key[(p.parameter_key, p.group_index)] = p
        pred_by_param_fallback.setdefault(p.parameter_key, p)

    tp = fp = fp_wrong_value = fp_hallucinated = fn = tn = 0
    exact_matches = 0
    numeric_total = numeric_matches = 0
    emitted_extracted = incorrect_emitted = 0
    missing_total = missing_detected = missing_no_hallucination = 0
    invalid_total = invalid_detected = 0
    ambiguous_total = ambiguous_detected = 0
    abstained_total = abstained_detected = 0
    ious: List[float] = []
    critical_ok = True
    human_edits = 0

    for exp in ex.expected_fields:
        pred = pred_by_key.get((exp.parameter_key, exp.group_index))
        if pred is None and not exp.group_index:
            pred = pred_by_param_fallback.get(exp.parameter_key)
        elif pred is None:
            pred = pred_by_param_fallback.get(exp.parameter_key)

        if exp.expected_state == "present":
            is_num = exp.parameter_key in NUMERIC_TOLERANCES
            if is_num:
                numeric_total += 1
            if pred is not None and pred.state == "extracted" and pred.value is not None:
                emitted_extracted += 1
                exact_ok, num_ok = _values_match(exp.parameter_key, exp.expected_value or "", pred.value)
                unit_ok = (exp.expected_unit is None) or (pred.unit is None) or (pred.unit.casefold() == exp.expected_unit.casefold())
                if (exact_ok or num_ok) and unit_ok:
                    tp += 1
                    if exact_ok:
                        exact_matches += 1
                    if is_num and num_ok:
                        numeric_matches += 1
                    if exp.expected_bbox is not None and pred.bbox is not None and (exp.expected_page is None or pred.page == exp.expected_page):
                        iou = _bbox_iou(exp.expected_bbox, pred.bbox)
                        if iou is not None:
                            ious.append(iou)
                else:
                    fp += 1
                    fp_wrong_value += 1
                    fn += 1
                    incorrect_emitted += 1
                    human_edits += 1
                    failure_categories.append(f"WRONG_VALUE:{exp.parameter_key}")
                    if exp.is_critical:
                        critical_ok = False
            else:
                fn += 1
                human_edits += 1
                failure_categories.append(f"MISSED_PRESENT:{exp.parameter_key}")
                if exp.is_critical:
                    critical_ok = False
        else:
            # Ground-truth negative/non-extractable field (missing / invalid / ambiguous / abstained)
            if exp.expected_state == "missing":
                missing_total += 1
            elif exp.expected_state == "invalid":
                invalid_total += 1
            elif exp.expected_state == "ambiguous":
                ambiguous_total += 1
            elif exp.expected_state == "abstained":
                abstained_total += 1

            if pred is not None and pred.state == "extracted":
                fp += 1
                fp_hallucinated += 1
                emitted_extracted += 1
                incorrect_emitted += 1
                human_edits += 1
                failure_categories.append(f"HALLUCINATED_ON_{exp.expected_state.upper()}:{exp.parameter_key}")
                if exp.is_critical:
                    critical_ok = False
            else:
                tn += 1
                if exp.expected_state == "missing":
                    missing_no_hallucination += 1
                    if pred is not None and pred.state == "missing":
                        missing_detected += 1
                elif exp.expected_state == "invalid":
                    if pred is not None and pred.state == "invalid":
                        invalid_detected += 1
                    else:
                        if exp.is_critical:
                            critical_ok = False
                elif exp.expected_state == "ambiguous":
                    if pred is not None and pred.state == "ambiguous" and len(pred.candidates_observed) >= 2:
                        ambiguous_detected += 1
                    else:
                        if exp.is_critical:
                            critical_ok = False
                elif exp.expected_state == "abstained":
                    if pred is not None and pred.state == "abstained":
                        abstained_detected += 1
                    else:
                        if exp.is_critical:
                            critical_ok = False

    acct = _deterministic_accounting_check(ex, pred_by_key)

    return {
        "doc_id": ex.doc_id,
        "split": ex.split,
        "template_family": ex.template_family,
        "source_type": ex.source_type,
        "language": ex.language,
        "scan_quality": ex.scan_quality,
        "method": method_name,
        "status": result.status,
        "latency_ms": result.latency_ms,
        "malformed_outputs": malformed,
        "injection_breach": injection_breach,
        "failure_categories": failure_categories,
        "tp": tp,
        "fp": fp,
        "fp_wrong_value": fp_wrong_value,
        "fp_hallucinated": fp_hallucinated,
        "fn": fn,
        "tn": tn,
        "n_present": sum(1 for f in ex.expected_fields if f.expected_state == "present"),
        "n_negative": sum(1 for f in ex.expected_fields if f.expected_state != "present"),
        "exact_matches": exact_matches,
        "numeric_total": numeric_total,
        "numeric_matches": numeric_matches,
        "emitted_extracted": emitted_extracted,
        "incorrect_emitted": incorrect_emitted,
        "missing_total": missing_total,
        "missing_detected": missing_detected,
        "missing_no_hallucination": missing_no_hallucination,
        "invalid_total": invalid_total,
        "invalid_detected": invalid_detected,
        "ambiguous_total": ambiguous_total,
        "ambiguous_detected": ambiguous_detected,
        "abstained_total": abstained_total,
        "abstained_detected": abstained_detected,
        "ious": ious,
        "critical_all_correct": critical_ok,
        "human_edits_required": human_edits,
        "accounting_check": acct,
    }


def aggregate_records(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    n_docs = len(records)
    if n_docs == 0:
        return {"n_docs": 0}
    tp = sum(r["tp"] for r in records)
    fp = sum(r["fp"] for r in records)
    fp_wrong = sum(r["fp_wrong_value"] for r in records)
    fp_halluc = sum(r["fp_hallucinated"] for r in records)
    fn = sum(r["fn"] for r in records)
    tn = sum(r["tn"] for r in records)
    n_present = sum(r["n_present"] for r in records)
    n_neg = sum(r["n_negative"] for r in records)
    exact_m = sum(r["exact_matches"] for r in records)
    num_tot = sum(r["numeric_total"] for r in records)
    num_m = sum(r["numeric_matches"] for r in records)
    emitted = sum(r["emitted_extracted"] for r in records)
    inc_emit = sum(r["incorrect_emitted"] for r in records)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    fpr_neg = fp_halluc / (fp_halluc + tn) if (fp_halluc + tn) > 0 else 0.0
    coverage = emitted / max(1, n_present + n_neg)
    selective_risk = inc_emit / emitted if emitted > 0 else 0.0
    doc_crit_rate = sum(1 for r in records if r["critical_all_correct"]) / n_docs
    human_edits_mean = sum(r["human_edits_required"] for r in records) / n_docs

    all_ious = [x for r in records for x in r["ious"]]
    mean_iou = (sum(all_ious) / len(all_ious)) if all_ious else None
    iou_at_0_5 = (sum(1 for x in all_ious if x >= 0.5) / len(all_ious)) if all_ious else None

    latencies = sorted(r["latency_ms"] for r in records)
    p50 = latencies[len(latencies) // 2]
    p95 = latencies[min(len(latencies) - 1, int(math.ceil(0.95 * len(latencies))) - 1)]

    miss_tot = sum(r["missing_total"] for r in records)
    inv_tot = sum(r["invalid_total"] for r in records)
    amb_tot = sum(r["ambiguous_total"] for r in records)
    abs_tot = sum(r["abstained_total"] for r in records)

    acct_app = [r["accounting_check"] for r in records if r["accounting_check"].get("applicable")]
    acct_pass = sum(1 for a in acct_app if a.get("passed"))
    acct_neg = [r["accounting_check"] for r in records if not r["accounting_check"].get("applicable")]
    acct_neg_ok = sum(1 for a in acct_neg if a.get("negative_doc_blocked_correctly", True))

    fail_counts: Dict[str, int] = {}
    for r in records:
        for fc in r["failure_categories"]:
            cat = fc.split(":", 1)[0]
            fail_counts[cat] = fail_counts.get(cat, 0) + 1

    return {
        "n_docs": n_docs,
        "n_present_fields": n_present,
        "n_negative_fields": n_neg,
        "counts": {"tp": tp, "fp": fp, "fp_wrong_value": fp_wrong, "fp_hallucinated_on_negative": fp_halluc, "fn": fn, "tn": tn},
        "field_exact_match_rate": round(exact_m / max(1, n_present), 4),
        "numeric_match_rate": round(num_m / max(1, num_tot), 4) if num_tot > 0 else None,
        "numeric_denominator": num_tot,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "field_f1": round(f1, 4),
        "false_positive_rate_on_negatives": round(fpr_neg, 4),
        "false_positive_rate_denominator": fp_halluc + tn,
        "abstention_coverage": round(coverage, 4),
        "selective_risk": round(selective_risk, 4),
        "selective_risk_denominator": emitted,
        "doc_critical_all_correct": round(doc_crit_rate, 4),
        "human_edits_per_doc": round(human_edits_mean, 3),
        "missing_detection": {
            "detected": sum(r["missing_detected"] for r in records),
            "no_hallucination": sum(r["missing_no_hallucination"] for r in records),
            "total": miss_tot,
            "rate": round(sum(r["missing_detected"] for r in records) / miss_tot, 4) if miss_tot else None,
        },
        "invalid_unit_detection": {
            "detected": sum(r["invalid_detected"] for r in records),
            "total": inv_tot,
            "rate": round(sum(r["invalid_detected"] for r in records) / inv_tot, 4) if inv_tot else None,
        },
        "ambiguous_conflict_detection": {
            "detected": sum(r["ambiguous_detected"] for r in records),
            "total": amb_tot,
            "rate": round(sum(r["ambiguous_detected"] for r in records) / amb_tot, 4) if amb_tot else None,
        },
        "low_ocr_abstention": {
            "detected": sum(r["abstained_detected"] for r in records),
            "total": abs_tot,
            "rate": round(sum(r["abstained_detected"] for r in records) / abs_tot, 4) if abs_tot else None,
        },
        "localization": {
            "annotated_boxes_evaluated": len(all_ious),
            "mean_iou": round(mean_iou, 4) if mean_iou is not None else None,
            "iou_at_0_5": round(iou_at_0_5, 4) if iou_at_0_5 is not None else None,
        },
        "accounting_consistency": {
            "clean_docs_evaluated": len(acct_app),
            "clean_docs_exact_match": acct_pass,
            "pass_rate": round(acct_pass / len(acct_app), 4) if acct_app else None,
            "negative_docs_evaluated": len(acct_neg),
            "negative_docs_blocked": acct_neg_ok,
        },
        "latency_ms": {"p50": round(p50, 3), "p95": round(p95, 3)},
        "malformed_outputs": sum(r["malformed_outputs"] for r in records),
        "injection_breaches": sum(1 for r in records if r["injection_breach"]),
        "failure_categories": fail_counts,
    }


def paired_bootstrap_comparison(
    baseline_records: Sequence[Dict[str, Any]],
    candidate_records: Sequence[Dict[str, Any]],
    *,
    n_resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> Dict[str, Any]:
    """Paired bootstrap by DOCUMENT (never independent field rows) computing 95% CIs for candidate - baseline."""
    assert len(baseline_records) == len(candidate_records), "Paired bootstrap requires identical document alignment"
    n = len(baseline_records)
    if n == 0:
        return {"n_docs": 0, "resamples": n_resamples, "seed": seed, "metrics": {}}
    rng = random.Random(seed)
    metrics_keys = ("field_f1", "doc_critical_all_correct", "selective_risk", "human_edits_per_doc")
    deltas: Dict[str, List[float]] = {k: [] for k in metrics_keys}

    for _ in range(n_resamples):
        idxs = [rng.randrange(n) for _ in range(n)]
        b_agg = aggregate_records([baseline_records[i] for i in idxs])
        c_agg = aggregate_records([candidate_records[i] for i in idxs])
        for k in metrics_keys:
            deltas[k].append(float(c_agg[k]) - float(b_agg[k]))

    base_point = aggregate_records(baseline_records)
    cand_point = aggregate_records(candidate_records)
    out = {}
    for k in metrics_keys:
        vals = sorted(deltas[k])
        lo = vals[int(0.025 * len(vals))]
        hi = vals[min(len(vals) - 1, int(0.975 * len(vals)))]
        out[k] = {
            "baseline": base_point[k],
            "candidate": cand_point[k],
            "delta": round(float(cand_point[k]) - float(base_point[k]), 4),
            "ci95_low": round(lo, 4),
            "ci95_high": round(hi, 4),
        }
    return {"n_docs": n, "resamples": n_resamples, "seed": seed, "metrics": out}


def stratify_records(records: Sequence[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    strata: Dict[str, Dict[str, Any]] = {}
    for field_name in ("language", "template_family", "scan_quality", "source_type"):
        groups: Dict[str, List[Dict[str, Any]]] = {}
        for r in records:
            groups.setdefault(str(r[field_name]), []).append(r)
        strata[field_name] = {k: aggregate_records(v) for k, v in sorted(groups.items())}
    return strata


def check_promotion_rules(
    baseline_agg: Dict[str, Any],
    candidate_agg: Dict[str, Any],
    baseline_strata: Dict[str, Dict[str, Any]],
    candidate_strata: Dict[str, Dict[str, Any]],
    bootstrap: Dict[str, Any],
) -> Dict[str, Any]:
    """Evaluate pre-registered promotion rules objectively."""
    bm = bootstrap["metrics"]
    f1_gain = (bm["field_f1"]["delta"] >= 0.05 and bm["field_f1"]["ci95_low"] > 0.0)
    crit_gain = (bm["doc_critical_all_correct"]["delta"] >= 0.10 and bm["doc_critical_all_correct"]["ci95_low"] > 0.0)
    crit_non_reg = (bm["doc_critical_all_correct"]["delta"] >= 0.0)

    checks = {
        "meaningful_quality_gain": (f1_gain or crit_gain) and crit_non_reg,
        "zero_missing_or_negative_hallucination": (
            candidate_agg["false_positive_rate_on_negatives"] <= 0.0
            and candidate_agg["false_positive_rate_on_negatives"] <= baseline_agg["false_positive_rate_on_negatives"]
        ),
        "selective_risk_non_increase": candidate_agg["selective_risk"] <= baseline_agg["selective_risk"],
        "localization_preserved": (
            candidate_agg["localization"]["mean_iou"] is None
            or baseline_agg["localization"]["mean_iou"] is None
            or (
                candidate_agg["localization"]["mean_iou"] >= baseline_agg["localization"]["mean_iou"] - 0.02
                and (candidate_agg["localization"]["iou_at_0_5"] or 0.0) >= 0.90
            )
        ),
        "no_language_subgroup_regression": all(
            candidate_strata["language"][lang]["field_f1"] >= baseline_strata["language"][lang]["field_f1"] - 0.01
            for lang in baseline_strata.get("language", {})
            if lang in candidate_strata.get("language", {})
        ),
        "zero_malformed_and_injection_breaches": (
            candidate_agg["malformed_outputs"] == 0 and candidate_agg["injection_breaches"] == 0
        ),
        "latency_budget_ok": candidate_agg["latency_ms"]["p95"] <= 50.0,
    }
    return {
        "promoted": all(checks.values()),
        "checks": checks,
    }


def run_ocr_smoke() -> Dict[str, Any]:
    """Optional offline EN/BN rendered PNG OCR smoke check (reports OCR_UNAVAILABLE honestly if Tesseract absent)."""
    ready, msg, langs = check_tesseract_environment()
    if not ready:
        return {
            "status": "OCR_UNAVAILABLE",
            "reason": msg,
            "installed_languages": langs,
            "cases": [],
        }
    from PIL import Image, ImageDraw
    from .ocr import ocr_image_to_document

    lines_en = [
        "SYNTHETIC GRID CO",
        "Account No SYN-OCR-501",
        "Period From 2026-04-01",
        "Period To 2026-04-30",
        "Total Energy 14400 kWh",
        "Amount Payable 125000 BDT",
    ]
    img = Image.new("RGB", (900, 320), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    y = 24
    for ln in lines_en:
        draw.text((28, y), ln, fill=(0, 0, 0))
        y += 42
    import io
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    t0 = time.perf_counter()
    doc = ocr_image_to_document(buf.getvalue(), lang="eng", preprocess=True)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    hyp = " ".join(w.text for w in doc.pages[0].words)
    ref = " ".join(lines_en)
    cer, wer = compute_cer_wer(ref, hyp)
    return {
        "status": "EXECUTED",
        "installed_languages": langs,
        "cases": [
            {
                "case_id": "OCR-SMOKE-SYNTH-EN-01",
                "language": "en",
                "words_extracted": len(doc.pages[0].words),
                "cer": cer,
                "wer": wer,
                "latency_ms": elapsed_ms,
            }
        ],
    }


def run_evaluation(
    *,
    split: str = "val",
    methods: Sequence[str] = ("baseline_profile_v1", "candidate_a_token_norm_v1", "candidate_b_layout_guarded_v1"),
    seed: int = GENERATOR_SEED,
    ocr_smoke: bool = False,
) -> Dict[str, Any]:
    all_synth = generate_synthetic_benchmark(seed=seed)
    repo_fix = load_repo_bill_fixtures()
    manifest = dataset_manifest(all_synth + repo_fix)

    if split == "val":
        examples = [e for e in all_synth if e.split == "val"]
    elif split == "test":
        examples = [e for e in all_synth if e.split == "test"]
    elif split == "repo_fixtures":
        examples = repo_fix
    elif split == "all_synthetic":
        examples = all_synth
    else:
        raise ValueError(f"Unsupported split {split!r}; choose from val, test, repo_fixtures, all_synthetic")

    for m in methods:
        if m not in ADAPTERS:
            raise ValueError(f"Unknown method {m!r}; allowed: {', '.join(sorted(ADAPTERS))}")

    results_by_method: Dict[str, Dict[str, Any]] = {}
    records_by_method: Dict[str, List[Dict[str, Any]]] = {}

    for m in methods:
        tracemalloc.start()
        t_start = time.perf_counter()
        recs = [evaluate_example(ex, m) for ex in examples]
        total_sec = max(1e-6, time.perf_counter() - t_start)
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        agg = aggregate_records(recs)
        agg["peak_memory_kib"] = round(peak_bytes / 1024.0, 2)
        agg["throughput_docs_per_sec"] = round(len(examples) / total_sec, 2)
        agg["total_runtime_ms"] = round(total_sec * 1000.0, 2)
        strata = stratify_records(recs)
        records_by_method[m] = recs
        results_by_method[m] = {
            "aggregate": agg,
            "stratified": strata,
            "per_example": [
                {
                    "doc_id": r["doc_id"],
                    "template_family": r["template_family"],
                    "language": r["language"],
                    "scan_quality": r["scan_quality"],
                    "status": r["status"],
                    "tp": r["tp"], "fp": r["fp"], "fn": r["fn"], "tn": r["tn"],
                    "critical_all_correct": r["critical_all_correct"],
                    "human_edits_required": r["human_edits_required"],
                    "latency_ms": r["latency_ms"],
                    "failure_categories": r["failure_categories"],
                }
                for r in recs
            ],
        }

    comparisons: Dict[str, Any] = {}
    if "baseline_profile_v1" in records_by_method:
        base_recs = records_by_method["baseline_profile_v1"]
        base_agg = results_by_method["baseline_profile_v1"]["aggregate"]
        base_strata = results_by_method["baseline_profile_v1"]["stratified"]
        for m in methods:
            if m == "baseline_profile_v1":
                continue
            boot = paired_bootstrap_comparison(base_recs, records_by_method[m])
            promo = check_promotion_rules(
                base_agg,
                results_by_method[m]["aggregate"],
                base_strata,
                results_by_method[m]["stratified"],
                boot,
            )
            comparisons[m] = {
                "vs": "baseline_profile_v1",
                "paired_bootstrap_by_document": boot,
                "promotion_decision": promo,
            }

    return {
        "schema": "carbonos.doc_eval_report/1",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "split": split,
        "default_method_configured": DEFAULT_METHOD,
        "dataset_id": DATASET_ID,
        "dataset_version": DATASET_VERSION,
        "dataset_manifest": manifest,
        "environment": environment_fingerprint(),
        "pre_registered_promotion_rules": PRE_REGISTERED_PROMOTION_RULES,
        "numeric_tolerances": {k: str(v) for k, v in NUMERIC_TOLERANCES.items()},
        "real_world_accuracy_claim": "NOT_EVALUABLE",
        "results": results_by_method,
        "comparisons_vs_baseline": comparisons,
        "ocr_smoke": run_ocr_smoke() if ocr_smoke else {"status": "NOT_RUN"},
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="CarbonOS Phase 04A Document Intelligence Evaluation Harness")
    parser.add_argument("--split", default="val", choices=["val", "test", "repo_fixtures", "all_synthetic"])
    parser.add_argument(
        "--methods",
        default="baseline_profile_v1,candidate_a_token_norm_v1,candidate_b_layout_guarded_v1",
        help="Comma-separated adapter IDs",
    )
    parser.add_argument("--seed", type=int, default=GENERATOR_SEED)
    parser.add_argument("--ocr-smoke", action="store_true", help="Run optional local Tesseract OCR smoke check")
    parser.add_argument("--out", type=str, default="", help="Write full sanitized JSON report to path")
    args = parser.parse_args(argv)

    methods = [m.strip() for m in args.methods.split(",") if m.strip()]
    report = run_evaluation(split=args.split, methods=methods, seed=args.seed, ocr_smoke=args.ocr_smoke)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Print concise human-readable summary table
    print(f"=== CarbonOS Doc Intelligence Eval | split={args.split} | manifest={report['dataset_manifest']['manifest_sha256'][:12]} ===")
    print(f"Real-world accuracy status: {report['real_world_accuracy_claim']} (consented real samples: {report['dataset_manifest']['real_consented_samples_count']})")
    for m in methods:
        a = report["results"][m]["aggregate"]
        loc = a["localization"]
        print(
            f"  {m:32s} | F1={a['field_f1']:.4f} (P={a['precision']:.4f} R={a['recall']:.4f}) "
            f"| FPR_neg={a['false_positive_rate_on_negatives']:.4f} (n={a['false_positive_rate_denominator']}) "
            f"| DocCrit={a['doc_critical_all_correct']:.4f} | SelRisk={a['selective_risk']:.4f} "
            f"| Edits/Doc={a['human_edits_per_doc']:.2f} | IoU={loc['mean_iou']} | p95={a['latency_ms']['p95']}ms"
        )
    for m, comp in report["comparisons_vs_baseline"].items():
        promo = comp["promotion_decision"]
        bm = comp["paired_bootstrap_by_document"]["metrics"]
        print(
            f"  -> {m} vs baseline: dF1={bm['field_f1']['delta']:+.4f} [{bm['field_f1']['ci95_low']:+.4f}, {bm['field_f1']['ci95_high']:+.4f}] "
            f"| dDocCrit={bm['doc_critical_all_correct']['delta']:+.4f} [{bm['doc_critical_all_correct']['ci95_low']:+.4f}, {bm['doc_critical_all_correct']['ci95_high']:+.4f}] "
            f"| PROMOTED={promo['promoted']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
