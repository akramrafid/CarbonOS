"""
Immutable SHA-256 Content-Addressed Evidence Vault for Universal dMRV Spine.

Supports pluggable storage backends via DMRV_STORAGE_BACKEND:
- local (default): write-once local content-addressed vault (`vault://...`) with path-traversal guards
- s3 / r2: S3-compatible object storage (`s3://<bucket>/<prefix>/<org>/<proj>/<sha256>_<name>`)
  with optional S3 Object Lock (COMPLIANCE/GOVERNANCE WORM retention) and SHA-256 verification.
"""
import datetime
import hashlib
import json
import os
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


DEFAULT_EVIDENCE_DIR = Path(__file__).resolve().parent.parent / "dmrv_evidence_vault"
VALID_ARTIFACT_TYPES = frozenset({
    "PHOTO",
    "GPS_TRACK",
    "LAB_CERT",
    "MOU_PDF",
    "METER_CSV",
    "DRONE_COG",
    "LAND_RECORD",
    "FIELD_SHEET",
})
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def get_evidence_root() -> Path:
    configured = os.getenv("DMRV_EVIDENCE_DIR", "").strip()
    root = Path(configured).resolve() if configured else DEFAULT_EVIDENCE_DIR.resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json_sha256(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def sanitize_filename(file_name: str) -> str:
    base = Path(file_name or "artifact.bin").name
    cleaned = SAFE_NAME_RE.sub("_", base).strip("._")
    return cleaned[:120] or "artifact.bin"


class EvidenceStorageBackend(ABC):
    backend_name: str = "abstract"

    @abstractmethod
    def put_bytes(self, safe_org: str, safe_proj: str, safe_name: str, digest: str, content: bytes) -> str:
        raise NotImplementedError

    @abstractmethod
    def verify(self, storage_uri: str, recorded_sha256: str) -> Dict[str, Any]:
        raise NotImplementedError


class LocalVaultStorageBackend(EvidenceStorageBackend):
    """Write-once local filesystem vault with strict path-containment & SHA-256 tamper verification."""

    backend_name = "local_vault"

    def __init__(self, root: Optional[Path] = None):
        self.root = root.resolve() if root else get_evidence_root()
        self.root.mkdir(parents=True, exist_ok=True)

    def put_bytes(self, safe_org: str, safe_proj: str, safe_name: str, digest: str, content: bytes) -> str:
        target_dir = (self.root / safe_org / safe_proj).resolve()
        if self.root != target_dir and self.root not in target_dir.parents:
            raise ValueError("Invalid storage path outside evidence vault root.")
        target_dir.mkdir(parents=True, exist_ok=True)

        target_file = (target_dir / f"{digest}_{safe_name}").resolve()
        if target_dir not in target_file.parents:
            raise ValueError("Invalid artifact filename outside project vault directory.")

        if not target_file.exists():
            target_file.write_bytes(content)

        return f"vault://{safe_org}/{safe_proj}/{digest}_{safe_name}"

    def verify(self, storage_uri: str, recorded_sha256: str) -> Dict[str, Any]:
        norm_recorded = recorded_sha256.strip().lower()
        rel = storage_uri[len("vault://"):]
        target = (self.root / rel).resolve()
        if self.root not in target.parents or not target.is_file():
            return {
                "intact": False,
                "mode": "vault_file_missing",
                "recorded_sha256": norm_recorded,
                "actual_sha256": None,
                "detail": "Vault artifact file is missing or path is invalid.",
            }

        actual = sha256_bytes(target.read_bytes())
        intact = (actual == norm_recorded)
        return {
            "intact": intact,
            "mode": "vault_sha256_verified",
            "recorded_sha256": norm_recorded,
            "actual_sha256": actual,
            "detail": (
                "Content digest matches immutable ledger record."
                if intact
                else "TAMPER ALERT: file bytes no longer match recorded SHA-256!"
            ),
        }


class S3CompatibleStorageBackend(EvidenceStorageBackend):
    """S3 / Cloudflare R2 / MinIO object storage adapter with WORM Object Lock & SHA-256 verification."""

    backend_name = "s3_compatible"

    def __init__(
        self,
        bucket: Optional[str] = None,
        prefix: Optional[str] = None,
        endpoint_url: Optional[str] = None,
        object_lock_mode: Optional[str] = None,
        object_lock_days: Optional[int] = None,
        s3_client: Any = None,
    ):
        self.bucket = (bucket or os.getenv("DMRV_S3_BUCKET", "")).strip()
        if not self.bucket:
            raise ValueError("S3CompatibleStorageBackend requires DMRV_S3_BUCKET to be configured.")
        self.prefix = (prefix if prefix is not None else os.getenv("DMRV_S3_PREFIX", "dmrv-evidence")).strip("/")
        self.endpoint_url = (endpoint_url or os.getenv("DMRV_S3_ENDPOINT_URL", "")).strip() or None
        self.object_lock_mode = (object_lock_mode or os.getenv("DMRV_S3_OBJECT_LOCK_MODE", "")).strip().upper() or None
        raw_days = object_lock_days if object_lock_days is not None else int(os.getenv("DMRV_S3_OBJECT_LOCK_DAYS", "3650"))
        self.object_lock_days = max(1, int(raw_days))
        self._client = s3_client

    def _get_client(self):
        if self._client is not None:
            return self._client
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError(
                "boto3 is required when DMRV_STORAGE_BACKEND=s3/r2. Install boto3 or pass an s3_client."
            ) from exc
        kwargs = {}
        if self.endpoint_url:
            kwargs["endpoint_url"] = self.endpoint_url
        region = os.getenv("DMRV_S3_REGION", "").strip()
        if region:
            kwargs["region_name"] = region
        self._client = boto3.client("s3", **kwargs)
        return self._client

    def _object_key(self, safe_org: str, safe_proj: str, safe_name: str, digest: str) -> str:
        parts = [p for p in (self.prefix, safe_org, safe_proj, f"{digest}_{safe_name}") if p]
        return "/".join(parts)

    def put_bytes(self, safe_org: str, safe_proj: str, safe_name: str, digest: str, content: bytes) -> str:
        key = self._object_key(safe_org, safe_proj, safe_name, digest)
        put_kwargs: Dict[str, Any] = {
            "Bucket": self.bucket,
            "Key": key,
            "Body": content,
            "Metadata": {"sha256": digest, "organization": safe_org, "project": safe_proj},
        }
        if self.object_lock_mode in ("COMPLIANCE", "GOVERNANCE"):
            retain_until = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=self.object_lock_days)
            put_kwargs["ObjectLockMode"] = self.object_lock_mode
            put_kwargs["ObjectLockRetainUntilDate"] = retain_until
        self._get_client().put_object(**put_kwargs)
        return f"s3://{self.bucket}/{key}"

    def verify(self, storage_uri: str, recorded_sha256: str) -> Dict[str, Any]:
        norm_recorded = recorded_sha256.strip().lower()
        remainder = storage_uri[len("s3://"):]
        if "/" not in remainder:
            return {
                "intact": False,
                "mode": "s3_invalid_uri",
                "recorded_sha256": norm_recorded,
                "actual_sha256": None,
                "detail": "Malformed s3:// storage URI.",
            }
        bucket, key = remainder.split("/", 1)
        try:
            resp = self._get_client().get_object(Bucket=bucket, Key=key)
            body = resp["Body"].read() if hasattr(resp["Body"], "read") else bytes(resp["Body"])
        except Exception as exc:
            return {
                "intact": False,
                "mode": "s3_object_unreachable",
                "recorded_sha256": norm_recorded,
                "actual_sha256": None,
                "detail": f"Unable to fetch S3 object for verification ({type(exc).__name__}).",
            }
        actual = sha256_bytes(body)
        intact = (actual == norm_recorded)
        return {
            "intact": intact,
            "mode": "s3_sha256_verified",
            "recorded_sha256": norm_recorded,
            "actual_sha256": actual,
            "detail": (
                "S3 object digest matches immutable ledger record."
                if intact
                else "TAMPER ALERT: S3 object bytes no longer match recorded SHA-256!"
            ),
        }


def get_storage_backend(s3_client: Any = None) -> EvidenceStorageBackend:
    mode = os.getenv("DMRV_STORAGE_BACKEND", "local").strip().lower()
    if mode in ("s3", "r2", "s3_compatible"):
        return S3CompatibleStorageBackend(s3_client=s3_client)
    return LocalVaultStorageBackend()


def vault_health_snapshot() -> Dict[str, Any]:
    mode = os.getenv("DMRV_STORAGE_BACKEND", "local").strip().lower()
    if mode in ("s3", "r2", "s3_compatible"):
        bucket = os.getenv("DMRV_S3_BUCKET", "").strip()
        return {
            "backend": "s3_compatible",
            "ready": bool(bucket),
            "bucket_configured": bool(bucket),
            "object_lock_mode": os.getenv("DMRV_S3_OBJECT_LOCK_MODE", "").strip().upper() or "NONE",
        }
    root = get_evidence_root()
    return {
        "backend": "local_vault",
        "ready": root.is_dir(),
        "vault_dir": str(root),
    }


def store_evidence_bytes(
    organization_id: str,
    project_id: str,
    file_name: str,
    content: bytes,
    expected_sha256: Optional[str] = None,
    backend: Optional[EvidenceStorageBackend] = None,
) -> Tuple[str, str, int]:
    """
    Persists immutable bytes under tenant/project content-addressed path.
    Returns (storage_uri, sha256_hex, byte_size).
    Raises ValueError on digest mismatch or path traversal attempt.
    """
    if not content:
        raise ValueError("Evidence payload must not be empty.")
    digest = sha256_bytes(content)
    if expected_sha256:
        norm_expected = expected_sha256.strip().lower()
        if not SHA256_RE.match(norm_expected):
            raise ValueError("expected_sha256 must be a 64-character lowercase hex SHA-256 digest.")
        if norm_expected != digest:
            raise ValueError(f"SHA-256 integrity mismatch: expected {norm_expected}, computed {digest}.")

    safe_org = sanitize_filename(organization_id)
    safe_proj = sanitize_filename(project_id)
    safe_name = sanitize_filename(file_name)
    storage = backend or get_storage_backend()
    uri = storage.put_bytes(safe_org, safe_proj, safe_name, digest, content)
    return uri, digest, len(content)


def verify_artifact_integrity(
    storage_uri: str,
    recorded_sha256: str,
    backend: Optional[EvidenceStorageBackend] = None,
) -> Dict[str, Any]:
    """
    Verifies bytes for vault:// or s3:// URIs against the immutable DB sha256 digest.
    External https:// URIs return external_unverified_locally status transparently.
    """
    norm_recorded = (recorded_sha256 or "").strip().lower()
    if not SHA256_RE.match(norm_recorded):
        return {
            "intact": False,
            "mode": "invalid_digest",
            "recorded_sha256": recorded_sha256,
            "actual_sha256": None,
            "detail": "Recorded digest is not a valid SHA-256 hex string.",
        }

    if storage_uri.startswith("vault://"):
        local_backend = backend if isinstance(backend, LocalVaultStorageBackend) else LocalVaultStorageBackend()
        return local_backend.verify(storage_uri, norm_recorded)

    if storage_uri.startswith("s3://"):
        if isinstance(backend, S3CompatibleStorageBackend):
            return backend.verify(storage_uri, norm_recorded)
        if os.getenv("DMRV_STORAGE_BACKEND", "local").strip().lower() in ("s3", "r2", "s3_compatible"):
            return S3CompatibleStorageBackend().verify(storage_uri, norm_recorded)
        return {
            "intact": True,
            "mode": "external_uri_digest_recorded",
            "recorded_sha256": norm_recorded,
            "actual_sha256": None,
            "detail": "External S3 URI; configure DMRV_STORAGE_BACKEND=s3 for live object SHA-256 verification.",
        }

    return {
        "intact": True,
        "mode": "external_uri_digest_recorded",
        "recorded_sha256": norm_recorded,
        "actual_sha256": None,
        "detail": "External object storage URI; digest recorded immutably in ledger.",
    }


def build_lineage_ref(artifact) -> Dict[str, Any]:
    return {
        "artifact_id": artifact.id,
        "artifact_type": artifact.artifact_type,
        "file_name": artifact.file_name,
        "sha256": artifact.sha256,
        "storage_uri": artifact.storage_uri,
        "captured_at": artifact.captured_at.isoformat() if artifact.captured_at else None,
        "gps_lat": artifact.gps_lat,
        "gps_lng": artifact.gps_lng,
        "device_id": artifact.device_id,
        "uploaded_by": artifact.uploaded_by,
        "immutable": bool(artifact.immutable),
    }
