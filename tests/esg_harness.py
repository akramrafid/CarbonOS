"""
Shared harness for ESG API tests: the ESG router in a minimal FastAPI app against an isolated
in-memory SQLite database and a temporary upload/vector directory (no torch, network or Gemini).
Import this module before anything from esg_rag: it configures the environment first.
"""
import os
import sys
import tempfile
import time
import unittest

TMP = tempfile.mkdtemp(prefix="esg-test-")
os.environ["CHROMA_PERSIST_DIR"] = os.path.join(TMP, "store")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(TMP, 'unused.sqlite3')}"
os.environ["ESG_AUTH_JWT_SECRET"] = "test-secret-" + "x" * 40
os.environ["ESG_PLATFORM_OPERATOR_SUBS"] = "operator-1"
os.environ.pop("ESG_AUTH_JWKS_URL", None)
os.environ["GEMINI_API_KEY"] = ""  # load_dotenv never overrides set vars: tests never call Gemini
os.environ["ESG_LLM_EXTRACTION_ENABLED"] = ""
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inference"))

import jwt  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, event, text  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from carbon_monitoring.database import Base  # noqa: E402
from esg_rag import models  # noqa: E402,F401
from esg_rag.database import EsgBase, get_db, upgrade  # noqa: E402
from esg_rag import demo, ledger_models, tenancy  # noqa: E402,F401
from esg_rag.models import ESGMembership  # noqa: E402
from esg_rag.router import plain_refusals, router  # noqa: E402

SECRET = os.environ["ESG_AUTH_JWT_SECRET"]
# Set to a disposable PostgreSQL database to run the API suites against Postgres + Alembic migrations.
TEST_DB = os.environ.get("ESG_TEST_DATABASE_URL")
LEGACY_TABLES = ("esg_rag_chunk", "esg_rag_document", "esg_rag_querylog", "esg_emission_factors")
_pg_engine = None
_pg_service_engine = None
SERVICE_ROLE = "carbonos_app_test"
SERVICE_PASSWORD = "disposable-test-only"


def make_engine():
    global _pg_engine
    if TEST_DB:
        if _pg_engine is None:
            _pg_engine = create_engine(TEST_DB)
            Base.metadata.create_all(_pg_engine, tables=[Base.metadata.tables[t] for t in LEGACY_TABLES])
            upgrade(TEST_DB)
            with _pg_engine.begin() as conn:
                if not conn.execute(text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": SERVICE_ROLE}).scalar():
                    conn.execute(text(f"CREATE ROLE {SERVICE_ROLE} LOGIN NOSUPERUSER NOBYPASSRLS PASSWORD '{SERVICE_PASSWORD}'"))
                for sql in tenancy.grant_ddl(SERVICE_ROLE):
                    conn.execute(text(sql))
        names = ", ".join(list(EsgBase.metadata.tables) + list(LEGACY_TABLES))
        with _pg_engine.begin() as conn:
            # Append-only triggers also refuse TRUNCATE; only the table owner can lift them, as this test role does.
            guarded = tenancy.APPEND_ONLY
            for t in guarded:
                conn.execute(text(f"ALTER TABLE {t} DISABLE TRIGGER USER"))
            conn.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
            for t in guarded:
                conn.execute(text(f"ALTER TABLE {t} ENABLE TRIGGER USER"))
        return _pg_engine
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(engine)
    EsgBase.metadata.create_all(engine)
    return engine


def service_engine(owner, **options):
    """The engine requests use. On PostgreSQL this is a role without ownership or BYPASSRLS, as in production, so every
    API test also tests the row-level security policies. On SQLite it is the same engine."""
    global _pg_service_engine
    if not TEST_DB:
        return owner
    url = owner.url.set(username=SERVICE_ROLE, password=SERVICE_PASSWORD)
    if options:
        return create_engine(url, **options)
    if _pg_service_engine is None:
        _pg_service_engine = create_engine(url)
    return _pg_service_engine


def token(sub, secret=SECRET, exp_in=300, **extra):
    claims = {"exp": int(time.time()) + exp_in, **extra}
    if sub is not None:
        claims["sub"] = sub
    return jwt.encode(claims, secret, algorithm="HS256")


def auth(sub, org=None):
    h = {"Authorization": f"Bearer {token(sub)}"}
    if org:
        h["X-Organization-Id"] = org
    return h


def pdf_page(*lines) -> bytes:
    """A small PDF with one page of text, so that uploads in tests are real documents."""
    text = " ".join(f"({line}) Tj 0 -16 Td" for line in lines)
    stream = f"BT /F1 11 Tf 60 740 Td {text} ET".encode("latin-1")
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
               b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, at = b"%PDF-1.4\n", []
    for n, body in enumerate(objects, start=1):
        at.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (n, body)
    table = b"".join(b"%010d 00000 n \n" % a for a in at)
    return out + b"xref\n0 6\n0000000000 65535 f \n" + table + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % len(out)


# A Bangladesh grid factor needs its document before a real report may use it. Test values point at a test document.
EVIDENCE = {"source_file_sha256": "0" * 64, "source_page_number": 1, "source_url": "https://example.org/test-fixture"}


class ESGApiTestCase(unittest.TestCase):
    demo_a = False  # True: Org A is a demonstration workspace, the only place for simulated meters

    def setUp(self):
        demo._demo_session_limiter._hits.clear()  # one limiter per process: without this, a test pays for earlier ones
        self.engine = make_engine()
        self.Session = sessionmaker(bind=self.engine)  # the tables' owner: sets up and inspects, sees every row
        self.ServiceSession = sessionmaker(bind=service_engine(self.engine), autoflush=False)  # as SessionLocal

        def override_db():
            db = self.ServiceSession()
            try:
                yield db
            finally:
                db.close()

        app = FastAPI()
        app.include_router(router)
        plain_refusals(app)
        app.dependency_overrides[get_db] = override_db
        self.app = app
        self.client = TestClient(app)

        self.org_a = self.client.post("/api/esg/organizations", json={"name": "Org A", "is_demo": self.demo_a}, headers=auth("user-a")).json()["id"]
        self.org_b = self.client.post("/api/esg/organizations", json={"name": "Org B"}, headers=auth("user-b")).json()["id"]

    def add_member(self, org, sub, role):
        db = self.Session()
        db.add(ESGMembership(organization_id=org, user_sub=sub, role=role))
        db.commit()
        db.close()

    def upload(self, sub, name, body, corpus="tenant_docs", org=None, extra=None):
        data = {"corpus": corpus, **(extra or {})}
        return self.client.post("/api/esg/ingest", files={"file": (name, body, "text/plain")},
                                data=data, headers=auth(sub, org))

