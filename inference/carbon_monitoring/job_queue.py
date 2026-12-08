"""
job_queue.py - Pluggable durable async task dispatch for dMRV satellite & MRV jobs.

Backends (selected via DMRV_QUEUE_BACKEND or CELERY_BROKER_URL):
- sqlite_wal (default durable persistent queue using SQLite WAL + atomic BEGIN IMMEDIATE leases)
- postgres (PostgreSQL FOR UPDATE SKIP LOCKED worker adapter)
- celery (Celery + Redis/AMQP broker when CELERY_BROKER_URL is set and `celery` is installed)
- durable_inprocess (FastAPI BackgroundTasks fallback)
"""
import datetime
import json
import os
import sqlite3
import uuid
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Callable, Dict, Optional

CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "")
_celery_app = None

if CELERY_BROKER_URL:
    try:
        from celery import Celery

        _celery_app = Celery(
            "carbonos_dmrv",
            broker=CELERY_BROKER_URL,
            backend=os.getenv("CELERY_RESULT_BACKEND", CELERY_BROKER_URL),
        )

        @_celery_app.task(name="carbon_monitoring.run_analysis_task")
        def _celery_run_analysis_task(job_id: str):
            from .router import run_async_analysis
            run_async_analysis(job_id)

    except ImportError:
        _celery_app = None


DEFAULT_QUEUE_DB = Path(__file__).resolve().parent.parent / "dmrv_worker_queue.db"


def _utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _iso(dt_val: datetime.datetime) -> str:
    return dt_val.isoformat()


class JobQueueBackend(ABC):
    backend_name: str = "abstract"

    @abstractmethod
    def enqueue(self, job_type: str, job_id: str, payload: Optional[Dict[str, Any]] = None,
                max_attempts: int = 3) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def claim_next(self, worker_id: str, lease_seconds: int = 300) -> Optional[Dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def complete(self, task_id: str, result: Optional[Dict[str, Any]] = None) -> bool:
        raise NotImplementedError

    @abstractmethod
    def fail(self, task_id: str, error: str, retryable: bool = True, backoff_seconds: int = 30) -> str:
        raise NotImplementedError

    @abstractmethod
    def stats(self) -> Dict[str, Any]:
        raise NotImplementedError


class SqliteWalQueueBackend(JobQueueBackend):
    """Durable zero-dependency queue backed by SQLite WAL mode with atomic lease claiming."""

    backend_name = "sqlite_wal"

    def __init__(self, db_path: Optional[Path] = None):
        configured = os.getenv("DMRV_QUEUE_DB_PATH", "").strip()
        self.db_path = Path(db_path) if db_path else (Path(configured) if configured else DEFAULT_QUEUE_DB)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS dmrv_queue_task (
                    id TEXT PRIMARY KEY,
                    job_type TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    max_attempts INTEGER NOT NULL DEFAULT 3,
                    worker_id TEXT,
                    available_at TEXT NOT NULL,
                    lease_until TEXT,
                    last_error TEXT,
                    result_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS ix_dmrv_queue_status_avail ON dmrv_queue_task (status, available_at)"
            )

    def enqueue(self, job_type: str, job_id: str, payload: Optional[Dict[str, Any]] = None,
                max_attempts: int = 3) -> Dict[str, Any]:
        now = _iso(_utc_now())
        task_id = str(uuid.uuid4())
        encoded = json.dumps(payload or {}, sort_keys=True, default=str)
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                INSERT INTO dmrv_queue_task (
                    id, job_type, job_id, payload_json, status, attempts, max_attempts,
                    available_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'PENDING', 0, ?, ?, ?, ?)
                """,
                (task_id, job_type, job_id, encoded, max(1, int(max_attempts)), now, now, now),
            )
            conn.execute("COMMIT")
        return {
            "id": task_id,
            "job_type": job_type,
            "job_id": job_id,
            "status": "PENDING",
            "attempts": 0,
            "max_attempts": max(1, int(max_attempts)),
        }

    def claim_next(self, worker_id: str, lease_seconds: int = 300) -> Optional[Dict[str, Any]]:
        now_dt = _utc_now()
        now = _iso(now_dt)
        lease_until = _iso(now_dt + datetime.timedelta(seconds=max(5, int(lease_seconds))))
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                """
                SELECT * FROM dmrv_queue_task
                WHERE (status = 'PENDING' AND available_at <= ?)
                   OR (status = 'RUNNING' AND lease_until IS NOT NULL AND lease_until <= ?)
                ORDER BY created_at ASC
                LIMIT 1
                """,
                (now, now),
            ).fetchone()
            if row is None:
                conn.execute("COMMIT")
                return None
            next_attempts = int(row["attempts"]) + 1
            conn.execute(
                """
                UPDATE dmrv_queue_task
                SET status = 'RUNNING', attempts = ?, worker_id = ?, lease_until = ?, updated_at = ?
                WHERE id = ?
                """,
                (next_attempts, worker_id, lease_until, now, row["id"]),
            )
            conn.execute("COMMIT")
            return {
                "id": row["id"],
                "job_type": row["job_type"],
                "job_id": row["job_id"],
                "payload": json.loads(row["payload_json"]),
                "status": "RUNNING",
                "attempts": next_attempts,
                "max_attempts": int(row["max_attempts"]),
                "worker_id": worker_id,
                "lease_until": lease_until,
            }

    def complete(self, task_id: str, result: Optional[Dict[str, Any]] = None) -> bool:
        now = _iso(_utc_now())
        encoded = json.dumps(result, sort_keys=True, default=str) if result is not None else None
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            cur = conn.execute(
                """
                UPDATE dmrv_queue_task
                SET status = 'COMPLETED', result_json = ?, lease_until = NULL, updated_at = ?
                WHERE id = ? AND status = 'RUNNING'
                """,
                (encoded, now, task_id),
            )
            conn.execute("COMMIT")
            return cur.rowcount == 1

    def fail(self, task_id: str, error: str, retryable: bool = True, backoff_seconds: int = 30) -> str:
        now_dt = _utc_now()
        now = _iso(now_dt)
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT attempts, max_attempts FROM dmrv_queue_task WHERE id = ?",
                (task_id,),
            ).fetchone()
            if row is None:
                conn.execute("COMMIT")
                return "NOT_FOUND"
            attempts = int(row["attempts"])
            max_attempts = int(row["max_attempts"])
            if retryable and attempts < max_attempts:
                delay = max(0, int(backoff_seconds)) * attempts
                avail = _iso(now_dt + datetime.timedelta(seconds=delay))
                next_status = "PENDING"
            else:
                avail = now
                next_status = "DEAD_LETTER"
            conn.execute(
                """
                UPDATE dmrv_queue_task
                SET status = ?, last_error = ?, available_at = ?, lease_until = NULL, updated_at = ?
                WHERE id = ?
                """,
                (next_status, str(error)[:2000], avail, now, task_id),
            )
            conn.execute("COMMIT")
            return next_status

    def stats(self) -> Dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT status, COUNT(*) AS cnt FROM dmrv_queue_task GROUP BY status"
            ).fetchall()
        counts = {r["status"]: int(r["cnt"]) for r in rows}
        return {
            "backend": self.backend_name,
            "db_path": str(self.db_path),
            "pending": counts.get("PENDING", 0),
            "running": counts.get("RUNNING", 0),
            "completed": counts.get("COMPLETED", 0),
            "dead_letter": counts.get("DEAD_LETTER", 0),
        }


class PostgresSkipLockedQueueBackend(JobQueueBackend):
    """Production PostgreSQL worker queue adapter using SELECT ... FOR UPDATE SKIP LOCKED."""

    backend_name = "postgres_skip_locked"
    CLAIM_SQL = (
        "SELECT id, job_type, job_id, payload_json, attempts, max_attempts "
        "FROM dmrv_queue_task "
        "WHERE (status = 'PENDING' AND available_at <= :now) "
        "   OR (status = 'RUNNING' AND lease_until IS NOT NULL AND lease_until <= :now) "
        "ORDER BY created_at ASC "
        "FOR UPDATE SKIP LOCKED LIMIT 1"
    )

    def __init__(self, database_url: Optional[str] = None):
        url = (database_url or os.getenv("DMRV_QUEUE_DATABASE_URL") or os.getenv("CARBON_DATABASE_URL") or "").strip()
        if not url.startswith(("postgresql://", "postgresql+", "postgres://")):
            raise RuntimeError(
                "PostgresSkipLockedQueueBackend requires a PostgreSQL database URL "
                "(set DMRV_QUEUE_DATABASE_URL or CARBON_DATABASE_URL)."
            )
        self.database_url = url

    def enqueue(self, job_type: str, job_id: str, payload: Optional[Dict[str, Any]] = None,
                max_attempts: int = 3) -> Dict[str, Any]:
        from sqlalchemy import create_engine, text
        task_id = str(uuid.uuid4())
        now = _iso(_utc_now())
        engine = create_engine(self.database_url)
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO dmrv_queue_task (id, job_type, job_id, payload_json, status, attempts, "
                    "max_attempts, available_at, created_at, updated_at) "
                    "VALUES (:id, :jt, :jid, :payload, 'PENDING', 0, :ma, :now, :now, :now)"
                ),
                {
                    "id": task_id,
                    "jt": job_type,
                    "jid": job_id,
                    "payload": json.dumps(payload or {}, sort_keys=True, default=str),
                    "ma": max(1, int(max_attempts)),
                    "now": now,
                },
            )
        return {"id": task_id, "job_type": job_type, "job_id": job_id, "status": "PENDING"}

    def claim_next(self, worker_id: str, lease_seconds: int = 300) -> Optional[Dict[str, Any]]:
        from sqlalchemy import create_engine, text
        now_dt = _utc_now()
        now = _iso(now_dt)
        lease_until = _iso(now_dt + datetime.timedelta(seconds=max(5, int(lease_seconds))))
        engine = create_engine(self.database_url)
        with engine.begin() as conn:
            row = conn.execute(text(self.CLAIM_SQL), {"now": now}).mappings().first()
            if row is None:
                return None
            next_attempts = int(row["attempts"]) + 1
            conn.execute(
                text(
                    "UPDATE dmrv_queue_task SET status = 'RUNNING', attempts = :att, "
                    "worker_id = :wid, lease_until = :lu, updated_at = :now WHERE id = :id"
                ),
                {"att": next_attempts, "wid": worker_id, "lu": lease_until, "now": now, "id": row["id"]},
            )
            return {
                "id": row["id"],
                "job_type": row["job_type"],
                "job_id": row["job_id"],
                "payload": json.loads(row["payload_json"]),
                "status": "RUNNING",
                "attempts": next_attempts,
                "max_attempts": int(row["max_attempts"]),
                "worker_id": worker_id,
            }

    def complete(self, task_id: str, result: Optional[Dict[str, Any]] = None) -> bool:
        from sqlalchemy import create_engine, text
        engine = create_engine(self.database_url)
        with engine.begin() as conn:
            res = conn.execute(
                text(
                    "UPDATE dmrv_queue_task SET status = 'COMPLETED', result_json = :res, "
                    "lease_until = NULL, updated_at = :now WHERE id = :id AND status = 'RUNNING'"
                ),
                {"res": json.dumps(result, default=str) if result is not None else None, "now": _iso(_utc_now()), "id": task_id},
            )
            return res.rowcount == 1

    def fail(self, task_id: str, error: str, retryable: bool = True, backoff_seconds: int = 30) -> str:
        from sqlalchemy import create_engine, text
        now_dt = _utc_now()
        now = _iso(now_dt)
        engine = create_engine(self.database_url)
        with engine.begin() as conn:
            row = conn.execute(
                text("SELECT attempts, max_attempts FROM dmrv_queue_task WHERE id = :id"),
                {"id": task_id},
            ).mappings().first()
            if row is None:
                return "NOT_FOUND"
            next_status = "PENDING" if (retryable and int(row["attempts"]) < int(row["max_attempts"])) else "DEAD_LETTER"
            avail = _iso(now_dt + datetime.timedelta(seconds=max(0, int(backoff_seconds)) * int(row["attempts"]))) if next_status == "PENDING" else now
            conn.execute(
                text(
                    "UPDATE dmrv_queue_task SET status = :st, last_error = :err, available_at = :av, "
                    "lease_until = NULL, updated_at = :now WHERE id = :id"
                ),
                {"st": next_status, "err": str(error)[:2000], "av": avail, "now": now, "id": task_id},
            )
            return next_status

    def stats(self) -> Dict[str, Any]:
        return {"backend": self.backend_name, "configured": True}


def get_queue_backend(db_path: Optional[Path] = None) -> JobQueueBackend:
    mode = os.getenv("DMRV_QUEUE_BACKEND", "sqlite_wal").strip().lower()
    if mode in ("postgres", "postgresql", "postgres_skip_locked"):
        return PostgresSkipLockedQueueBackend()
    return SqliteWalQueueBackend(db_path=db_path)


def active_queue_backend() -> str:
    if _celery_app is not None:
        return "celery"
    mode = os.getenv("DMRV_QUEUE_BACKEND", "").strip().lower()
    if mode in ("postgres", "postgresql", "postgres_skip_locked"):
        return "postgres_skip_locked"
    if mode == "sqlite_wal":
        return "sqlite_wal"
    return "durable_inprocess"


def queue_health_snapshot(db_path: Optional[Path] = None) -> Dict[str, Any]:
    backend = active_queue_backend()
    if backend == "celery":
        return {"backend": "celery", "ready": True, "broker_configured": True}
    if backend == "postgres_skip_locked":
        url = (os.getenv("DMRV_QUEUE_DATABASE_URL") or os.getenv("CARBON_DATABASE_URL") or "").strip()
        return {
            "backend": "postgres_skip_locked",
            "ready": url.startswith(("postgresql://", "postgresql+", "postgres://")),
        }
    q = SqliteWalQueueBackend(db_path=db_path)
    return {"ready": True, **q.stats()}


def dispatch_analysis_job(background_tasks, job_id: str, worker_fn: Callable[[str], None]) -> str:
    """
    Dispatches an asynchronous AnalysisJob using Celery (if configured), durable SQLite WAL tracking,
    or FastAPI BackgroundTasks.
    """
    if _celery_app is not None:
        _celery_app.send_task("carbon_monitoring.run_analysis_task", args=[job_id])
        return "celery"
    if os.getenv("DMRV_QUEUE_BACKEND", "").strip().lower() == "sqlite_wal":
        q = SqliteWalQueueBackend()
        q.enqueue("satellite_analysis", job_id, {"job_id": job_id})
        background_tasks.add_task(worker_fn, job_id)
        return "sqlite_wal"
    background_tasks.add_task(worker_fn, job_id)
    return "durable_inprocess"
