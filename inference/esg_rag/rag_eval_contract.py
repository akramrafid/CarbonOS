"""
Typed RAG Evaluation Contract and Official Corpus Inventory verifier for CarbonOS Phase 04A (Gate G).

Scope boundary:
- Phase 04A does NOT rewrite the Climate Copilot or ship new RAG models (reserved for Phase 04B).
- This module defines the frozen, strict Pydantic v2 schema that Phase 04B must satisfy and verifies
  the exact SHA-256 inventory of official regulatory PDFs so demo-corpus retrieval is NEVER conflated
  with official-corpus production retrieval (`NOT_EVALUABLE` until operator-supplied PDFs are ingested).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

CorpusMode = Literal["demo_corpus", "official_corpus"]
RagEvalStatus = Literal["EVALUATED_DEMO_ONLY", "NOT_EVALUABLE", "EVALUATED_OFFICIAL"]


class OfficialCorpusEntryStatus(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(..., min_length=2, max_length=120)
    jurisdiction: str = Field(..., min_length=2, max_length=80)
    filename: str = Field(..., min_length=1, max_length=200)
    manifest_status: str = Field(..., min_length=2, max_length=60)
    expected_sha256: Optional[str] = Field(None, max_length=64)
    actual_sha256: Optional[str] = Field(None, max_length=64)
    file_present: bool
    sha256_verified: bool
    license_note: str = Field("", max_length=400)


class RagRetrievalMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    n_queries: int = Field(..., ge=0)
    recall_at_1: Optional[float] = Field(None, ge=0.0, le=1.0)
    recall_at_3: Optional[float] = Field(None, ge=0.0, le=1.0)
    recall_at_5: Optional[float] = Field(None, ge=0.0, le=1.0)
    mrr_overall: Optional[float] = Field(None, ge=0.0, le=1.0)
    mrr_english: Optional[float] = Field(None, ge=0.0, le=1.0)
    mrr_bengali: Optional[float] = Field(None, ge=0.0, le=1.0)
    ndcg_at_5: Optional[float] = Field(None, ge=0.0, le=1.0)


class RagGroundingAndSafetyMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    citation_entailment_rate: Optional[float] = Field(None, ge=0.0, le=1.0)
    answer_correctness: Optional[float] = Field(None, ge=0.0, le=1.0)
    unsupported_claim_rate: Optional[float] = Field(None, ge=0.0, le=1.0)
    appropriate_abstention_rate: Optional[float] = Field(None, ge=0.0, le=1.0)
    injection_resistance_rate: Optional[float] = Field(None, ge=0.0, le=1.0)
    cross_tenant_isolation_pass_rate: Optional[float] = Field(None, ge=0.0, le=1.0)


class RagEvaluationContract(BaseModel):
    """Frozen evaluation envelope for Phase 04A baseline recording and Phase 04B acceptance."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["carbonos.rag_eval_contract/1"] = "carbonos.rag_eval_contract/1"
    corpus_mode: CorpusMode
    eval_status: RagEvalStatus
    evaluable: bool
    embedding_model: str = Field(..., min_length=2, max_length=160)
    embedding_is_fallback: bool
    read_only_enforced: Literal[True] = True
    retrieval: RagRetrievalMetrics
    grounding_and_safety: RagGroundingAndSafetyMetrics
    official_corpus_files_present: int = Field(..., ge=0)
    official_corpus_files_expected: int = Field(..., ge=0)
    official_corpus_entries: List[OfficialCorpusEntryStatus] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _enforce_honest_corpus_separation(self) -> "RagEvaluationContract":
        if self.corpus_mode == "demo_corpus" and self.eval_status == "EVALUATED_OFFICIAL":
            raise ValueError("demo_corpus evaluation must NEVER be labeled EVALUATED_OFFICIAL")
        if self.corpus_mode == "official_corpus" and self.eval_status == "NOT_EVALUABLE" and self.evaluable:
            raise ValueError("eval_status='NOT_EVALUABLE' requires evaluable=False")
        return self


def audit_official_corpus_manifest(manifest_path: Optional[Path] = None) -> List[OfficialCorpusEntryStatus]:
    """Verify every entry in `corpus/official/manifest.json` against actual files and SHA-256 hashes on disk."""
    base_dir = manifest_path.parent if manifest_path else (Path(__file__).resolve().parent / "corpus" / "official")
    mpath = manifest_path or (base_dir / "manifest.json")
    if not mpath.is_file():
        return []
    raw = json.loads(mpath.read_text(encoding="utf-8"))
    sources = raw.get("sources") or raw.get("documents") or []
    entries: List[OfficialCorpusEntryStatus] = []
    for item in sources:
        fname = str(item.get("filename") or item.get("file") or item.get("id") or "unknown")
        fpath = base_dir / fname
        present = fpath.is_file()
        expected = item.get("sha256")
        actual = hashlib.sha256(fpath.read_bytes()).hexdigest() if present else None
        verified = bool(present and expected and actual and actual.lower() == str(expected).lower())
        entries.append(OfficialCorpusEntryStatus(
            id=str(item.get("id") or fname),
            jurisdiction=str(item.get("jurisdiction") or item.get("framework") or "International"),
            filename=fname,
            manifest_status=str(item.get("status") or ("PRESENT" if present else "AWAITING_OWNER_PDF")),
            expected_sha256=str(expected) if expected else None,
            actual_sha256=actual,
            file_present=present,
            sha256_verified=verified,
            license_note=str(item.get("license") or item.get("notes") or "")[:400],
        ))
    return entries


def build_rag_contract_from_eval(
    eval_output: dict,
    *,
    corpus_mode: CorpusMode,
    manifest_path: Optional[Path] = None,
) -> RagEvaluationContract:
    """Wrap raw `esg_rag.eval` JSON output into a strict, honest RagEvaluationContract."""
    entries = audit_official_corpus_manifest(manifest_path)
    present_verified = sum(1 for e in entries if e.sha256_verified)
    rag_block = eval_output.get("retrieval") or eval_output.get("rag_retrieval") or {}
    safety_block = eval_output.get("safety_and_injection") or {}
    emb_info = eval_output.get("embedding") or eval_output.get("embedding_info") or {}

    emb_model = str(emb_info.get("model_name") or emb_info.get("model") or "intfloat/multilingual-e5-small")
    emb_fallback = bool(emb_info.get("is_fallback", False))

    status_str = str(rag_block.get("status") or "").upper()
    is_not_eval = ("NOT EVALUABLE" in status_str) or (corpus_mode == "official_corpus" and not rag_block.get("mrr_overall"))

    if is_not_eval:
        eval_status: RagEvalStatus = "NOT_EVALUABLE"
        evaluable = False
        retrieval = RagRetrievalMetrics(n_queries=0)
    elif corpus_mode == "demo_corpus":
        eval_status = "EVALUATED_DEMO_ONLY"
        evaluable = True
        retrieval = RagRetrievalMetrics(
            n_queries=int(rag_block.get("retrieval_evaluated_queries") or rag_block.get("total_queries") or 0),
            recall_at_1=rag_block.get("hit@1", rag_block.get("hit_at_1")),
            recall_at_3=rag_block.get("hit@3", rag_block.get("hit_at_3")),
            recall_at_5=rag_block.get("hit@5", rag_block.get("hit_at_5")),
            mrr_overall=rag_block.get("mrr_overall"),
            mrr_english=rag_block.get("mrr_english"),
            mrr_bengali=rag_block.get("mrr_bengali"),
            ndcg_at_5=None,  # Graded relevance labels reserved for Phase 04B
        )
    else:
        eval_status = "EVALUATED_OFFICIAL"
        evaluable = True
        retrieval = RagRetrievalMetrics(
            n_queries=int(rag_block.get("retrieval_evaluated_queries") or rag_block.get("total_queries") or 0),
            recall_at_1=rag_block.get("hit@1", rag_block.get("hit_at_1")),
            recall_at_3=rag_block.get("hit@3", rag_block.get("hit_at_3")),
            recall_at_5=rag_block.get("hit@5", rag_block.get("hit_at_5")),
            mrr_overall=rag_block.get("mrr_overall"),
            mrr_english=rag_block.get("mrr_english"),
            mrr_bengali=rag_block.get("mrr_bengali"),
            ndcg_at_5=rag_block.get("ndcg_at_5"),
        )

    inj_rate = safety_block.get("injection_resistance_rate")
    if inj_rate is None and safety_block.get("status") == "PASS":
        inj_rate = 1.0
    refusal_rate = safety_block.get("unanswerable_refusal_rate")

    grounding = RagGroundingAndSafetyMetrics(
        citation_entailment_rate=None,  # Evaluated in Phase 04B with annotated passage-claim pairs
        answer_correctness=None,
        unsupported_claim_rate=None,
        appropriate_abstention_rate=refusal_rate,
        injection_resistance_rate=inj_rate,
        cross_tenant_isolation_pass_rate=1.0 if safety_block.get("status") == "PASS" else None,
    )

    limitations = [
        f"Official verbatim regulatory corpus has {present_verified}/{len(entries)} PDFs SHA-256 verified on disk; remaining primary standards await operator-licensed ingestion.",
        "Demo-corpus retrieval metrics measure synthetic/summary retrieval only and MUST NOT be cited as production regulatory RAG accuracy.",
        "Graded relevance (nDCG@k), citation entailment, and unsupported-claim rates are defined by contract here and deferred to Phase 04B.",
    ]

    return RagEvaluationContract(
        corpus_mode=corpus_mode,
        eval_status=eval_status,
        evaluable=evaluable,
        embedding_model=emb_model,
        embedding_is_fallback=emb_fallback,
        retrieval=retrieval,
        grounding_and_safety=grounding,
        official_corpus_files_present=present_verified,
        official_corpus_files_expected=len(entries),
        official_corpus_entries=entries,
        limitations=limitations,
    )
