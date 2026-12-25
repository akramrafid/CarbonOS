"""
Standalone ESG service: the /api/esg routes without the farmers-AI / satellite stack (no torch).

    cd inference && uvicorn esg_app:app --port 8100

Production settings are validated at startup (ESG_ENV=production refuses to start insecurely).
"""
import json
import logging
import os
import threading
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from esg_rag import demo, tenancy
from esg_rag.database import SessionLocal, init_db
from esg_rag.document_store import UPLOADS_DIR
from esg_rag.router import plain_refusals, router as esg_router

log = logging.getLogger("esg.http")
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(message)s")

ENV = os.getenv("ESG_ENV", "development")


def validate_config():
    """Refuse to start a production deployment that would run open or leak data."""
    if ENV != "production":
        return
    problems = []
    if not os.getenv("ESG_AUTH_JWKS_URL"):
        problems.append("ESG_AUTH_JWKS_URL (OIDC) is required in production")
    if not (os.getenv("ESG_AUTH_ISSUER") and os.getenv("ESG_AUTH_AUDIENCE")):
        problems.append("ESG_AUTH_ISSUER and ESG_AUTH_AUDIENCE are required in production")
    if not os.getenv("DATABASE_URL", "").startswith("postgresql"):
        problems.append("DATABASE_URL must point to PostgreSQL in production")
    origins = os.getenv("ALLOWED_ORIGINS", "")
    if not origins or "*" in origins or "localhost" in origins:
        problems.append("ALLOWED_ORIGINS must list the production web origins only")
    access_mode = os.getenv("ESG_ACCESS_MODE", "protected").strip().lower()
    if access_mode and access_mode != "protected":
        problems.append("ESG_ACCESS_MODE must be 'protected' (or unset) in production")
    if os.getenv("ESG_LLM_EXTRACTION_ENABLED", "").lower() == "true" and not os.getenv("ESG_LLM_PROCESSING_TERMS_REF"):
        problems.append("ESG_LLM_PROCESSING_TERMS_REF must reference the signed data-processing terms before enabling LLM extraction")
    if os.getenv("ESG_OCR_REQUIRED", "").lower() in ("true", "1") or os.getenv("ESG_REQUIRE_OCR", "").lower() in ("true", "1"):
        from esg_rag.ocr import check_tesseract_environment
        ready, msg, _ = check_tesseract_environment()
        if not ready:
            problems.append(f"OCR required at startup: {msg}")
    if problems:
        raise RuntimeError("Insecure ESG configuration: " + "; ".join(problems))


validate_config()
app = FastAPI(title="CarbonOS ESG API", version="1.0.0",
              docs_url=None if ENV == "production" else "/docs", redoc_url=None)

app.add_middleware(GZipMiddleware, minimum_size=1024)  # a calculation run is 70 KB as text and 6 KB compressed
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000,http://127.0.0.1:3000").split(",") if o.strip()],
    allow_credentials=False,  # bearer tokens, no cookies
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Organization-Id", "X-Request-Id"],
    expose_headers=["X-Request-Id", "X-Error-Code", "Retry-After", "X-Content-SHA256", "Content-Disposition", "X-Page-Count", "X-Coord-Width", "X-Coord-Height"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("x-request-id", "")[:64] or uuid.uuid4().hex
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        # Never return stack traces; the request id links the user's report to the server log.
        log.exception("unhandled error request_id=%s path=%s", request_id, request.url.path)
        response = JSONResponse({"detail": "Internal error", "request_id": request_id}, status_code=500)
    response.headers["X-Request-Id"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Cache-Control"] = "no-store"
    # Logs carry structured metadata only — never bodies, tokens, secrets or document text.
    log.info(json.dumps({
        "service": "carbonos-esg",
        "request_id": request_id,
        "method": request.method,
        "path": request.url.path,
        "status": response.status_code,
        "latency_ms": round((time.perf_counter() - started) * 1000, 1),
    }))
    return response


@app.on_event("startup")
def startup():
    init_db()
    threading.Thread(target=demo.prepare_spare, daemon=True).start()


@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "carbonos-esg"}


@app.get("/readyz")
def readyz():
    checks = {"database": "ok", "storage": "ok"}
    ready = True
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            # Where tenants are kept apart: in the database as well, or by the application's own filters only.
            checks["tenant_isolation"] = ("application_only" if tenancy.runtime_role_problems(db.connection())
                                          else "row_level_security")
    except Exception:
        checks["database"] = "unavailable"
        ready = False

    try:
        UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        if not os.access(UPLOADS_DIR, os.W_OK):
            checks["storage"] = "not_writable"
            ready = False
    except Exception:
        checks["storage"] = "unavailable"
        ready = False

    if not ready:
        return JSONResponse({"status": "unavailable", "checks": checks}, status_code=503)
    return {"status": "ready", "service": "carbonos-esg", "checks": checks}


app.include_router(esg_router)
plain_refusals(app)
