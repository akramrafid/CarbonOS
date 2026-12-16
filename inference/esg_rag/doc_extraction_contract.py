"""
Strict typed contracts for CarbonOS Phase 04A document intelligence outputs and readiness status.

Security & scientific invariants enforced at schema validation time:
- `extra="forbid"` rejects unexpected or unsafe fields from any extractor or adapter.
- Model/extractor proposals NEVER claim human verification (`human_verification_status == "unverified"`
  and `human_review_required == True`).
- Non-extracted states (`missing`, `invalid`, `ambiguous`, `abstained`) MUST carry `value=None` and an
  explicit `abstain_reason`, preventing silent zero-coercion or guessed defaults.
- `model_confidence` is populated ONLY when measured (e.g. OCR word confidence); rule matches emit `None`.
- Bounding boxes are validated for finite coordinates (`x1 > x0`, `y1 > y0`) and carry an explicit
  `coord_space` so the Evidence Vault preview never rescales silently.
"""
from __future__ import annotations

import math
import re
from typing import Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

FieldState = Literal["extracted", "missing", "invalid", "ambiguous", "abstained"]
ExtractionStatus = Literal["pending", "running", "succeeded", "partial", "failed", "unavailable"]
CoordinateSpace = Literal["pdf_points", "image_pixels_300dpi", "image_pixels", "layout_points"]
EngineReadiness = Literal["available", "configured", "experimental", "unavailable"]

_PARAM_KEY_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_text(val: str, max_len: int) -> str:
    return _CONTROL_CHARS_RE.sub("", val)[:max_len]


class ExtractedFieldProposal(BaseModel):
    """Single review-only field proposal produced by a document intelligence adapter."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    parameter_key: str = Field(..., min_length=3, max_length=100)
    group_index: str = Field("", max_length=200)
    state: FieldState
    value: Optional[str] = Field(None, max_length=500)
    unit: Optional[str] = Field(None, max_length=40)
    raw_text: str = Field("", max_length=1000)
    page: Optional[int] = Field(None, ge=1, le=500)
    bbox: Optional[Tuple[float, float, float, float]] = None
    coord_space: CoordinateSpace = "pdf_points"
    extraction_method: str = Field(..., min_length=2, max_length=80)
    extraction_version: str = Field(..., min_length=1, max_length=40)
    evidence_ref: str = Field(..., min_length=4, max_length=200)
    model_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    human_verification_status: Literal["unverified"] = "unverified"
    abstain_reason: Optional[str] = Field(None, max_length=120)
    candidates_observed: List[str] = Field(default_factory=list, max_length=20)

    @field_validator("parameter_key")
    @classmethod
    def _validate_param_key(cls, v: str) -> str:
        if not _PARAM_KEY_RE.fullmatch(v):
            raise ValueError(f"Invalid parameter_key format: {v!r}")
        return v

    @field_validator("raw_text")
    @classmethod
    def _clean_raw_text(cls, v: str) -> str:
        return _sanitize_text(v, 1000)

    @field_validator("bbox")
    @classmethod
    def _validate_bbox(cls, v: Optional[Tuple[float, float, float, float]]):
        if v is None:
            return None
        x0, y0, x1, y1 = v
        if not all(math.isfinite(c) for c in (x0, y0, x1, y1)):
            raise ValueError("bbox coordinates must be finite numbers")
        if x0 < 0 or y0 < 0 or x1 <= x0 or y1 <= y0:
            raise ValueError(f"bbox must satisfy 0 <= x0 < x1 and 0 <= y0 < y1, got {v!r}")
        return (round(float(x0), 2), round(float(y0), 2), round(float(x1), 2), round(float(y1), 2))

    @model_validator(mode="after")
    def _enforce_state_invariants(self) -> "ExtractedFieldProposal":
        if self.state == "extracted":
            if self.value is None or str(self.value).strip() == "":
                raise ValueError("state='extracted' requires a non-empty normalized value")
        else:
            if self.value is not None:
                raise ValueError(f"state={self.state!r} must have value=None (never invent or coerce values)")
            if not self.abstain_reason:
                raise ValueError(f"state={self.state!r} requires a non-empty abstain_reason")
        if self.state == "ambiguous" and len(self.candidates_observed) < 2:
            raise ValueError("state='ambiguous' must record at least two candidates_observed for human review")
        return self


class DocumentExtractionResult(BaseModel):
    """Typed, review-only extraction envelope for one uploaded or benchmarked document."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: ExtractionStatus
    extraction_method: str = Field(..., min_length=2, max_length=80)
    extraction_version: str = Field(..., min_length=1, max_length=40)
    document_sha256: str = Field(..., min_length=16, max_length=64)
    profile_key: Optional[str] = Field(None, max_length=100)
    coord_space: CoordinateSpace = "pdf_points"
    fields: List[ExtractedFieldProposal] = Field(default_factory=list)
    unmapped_count: int = Field(0, ge=0)
    findings: List[Dict[str, object]] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    latency_ms: float = Field(0.0, ge=0.0)
    human_review_required: Literal[True] = True
    real_world_accuracy_claim: Literal["NOT_EVALUABLE"] = "NOT_EVALUABLE"

    @model_validator(mode="after")
    def _validate_status_consistency(self) -> "DocumentExtractionResult":
        if self.status in ("failed", "unavailable") and any(f.state == "extracted" for f in self.fields):
            raise ValueError(f"status={self.status!r} cannot carry extracted field values")
        return self


class EngineCapabilityState(BaseModel):
    """Availability status of a single local or optional document intelligence engine."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(..., min_length=2, max_length=80)
    label: str = Field(..., min_length=2, max_length=120)
    version: str = Field(..., min_length=1, max_length=40)
    status: EngineReadiness
    is_default: bool = False
    local_only: bool = True
    reason: str = Field(..., min_length=2, max_length=400)


class DocumentIntelligenceStatus(BaseModel):
    """Feature availability and model readiness registry for Evidence Vault."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    default_method: str
    available_methods: List[str]
    review_only_enforced: Literal[True] = True
    auto_verification_enabled: Literal[False] = False
    real_world_accuracy_status: Literal["NOT_EVALUABLE"] = "NOT_EVALUABLE"
    real_world_samples_count: int = Field(0, ge=0)
    engines: List[EngineCapabilityState]
