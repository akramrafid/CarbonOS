# 04 — Reproducible Development Environment Guide

- **Verified Environment:** macOS arm64 / Ubuntu Linux CI compatible
- **Node.js Verified:** `v25.2.0` (CI pinned to **Node 22 LTS**; supported `>= 20.9` for Next.js `16.5.1`)
- **Python Verified:** `Python 3.12.6` (CI pinned to **Python 3.12**; supported `>= 3.10`)

---

## 1. Clean-Machine Setup Commands (Reproducible & Isolated)

### 1.1 Frontend (Next.js 16 + Locked Dependencies)
```bash
npm ci
npm run env:check
npm run lint
npm run typecheck
npm test
npm run build
```

### 1.2 Python Isolated Virtual Environment (ESG + dMRV + Django)
All Python test and backend dependencies are unified in root [requirements-test.txt](../../../requirements-test.txt), composing `inference/requirements-esg-dev.txt`, `backend/requirements.txt`, `pytest`, scientific libraries (`scipy`, `shapely`, `scikit-learn`, `xgboost`, `joblib`, `Pillow`, `pypdf`, `cryptography`, `opencv-python-headless`, `networkx`), and CPU-only `torch`/`torchvision`:

```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements-test.txt
```
*(No global system Python packages are modified. `.venv/` is gitignored.)*

### 1.3 Environment Variable Templates & Validation
Updated to remove obsolete Vite `VITE_*` / `:5173` references:
- Root template: `.env.example` (Next.js `FASTAPI_BACKEND_URL`, `DJANGO_BACKEND_URL`, `NEXT_PUBLIC_*`, backend keys, isolated test DB variables)
- FastAPI template: `inference/.env.example` (`ALLOWED_ORIGINS` updated to `localhost:3000`)
- Django template: `backend/.env.example` (`CORS_ALLOWED_ORIGINS` updated to `localhost:3000`)
- Automated Validator: `npm run env:check` (`scripts/validate_env.mjs`) — rejects secret-like `NEXT_PUBLIC_*` variable names (`*SECRET*`, `*KEY`, `*PASSWORD*`, `*TOKEN`), warns on deprecated `VITE_*` vars, verifies template existence, and enforces `>= 32`-char JWT secret under `--strict` / `ESG_ENV=production`.

---

## 2. Documented Development & Isolated Test Startup Commands

| Service / Task | Command | Port / DB Isolation |
|---|---|---|
| **Next.js Dev Server** | `npm run dev` | `http://127.0.0.1:3000` |
| **Next.js Production Preview** | `npm run build && npx next start -H 127.0.0.1 -p 3105` | `http://127.0.0.1:3105` |
| **FastAPI ESG + dMRV API** | `cd inference && ../.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000` | `:8000` (SQLite dev or `DATABASE_URL`) |
| **Django Farmers AI + Registry Bridge** | `DJANGO_DEBUG=True ../.venv/bin/python backend/manage.py runserver 127.0.0.1:8001` | `:8001` (isolated SQLite/Postgres) |
| **ESG Pytest Suite (Isolated SQLite)** | `.venv/bin/python -m pytest -c pyproject.toml --rootdir=. tests/test_esg_*.py tests/test_tenant_isolation.py tests/test_carbon_security.py` | Ephemeral temp SQLite per test |
| **Django Tests (In-Memory SQLite)** | `DJANGO_SECRET_KEY="<50+char-test-key>" DJANGO_DEBUG=True .venv/bin/python backend/manage.py test farmers_ai national_registry_bridge` | `file:memorydb_default` |
| **Playwright Smoke + Axe-Core** | `BASE_URL=http://127.0.0.1:3105 QA_BASE_URL=http://127.0.0.1:3105 npx playwright test tests/e2e/phase01a-smoke.spec.ts --project=desktop-chromium` | Reads running local prod build |
| **Lighthouse Desktop + Mobile 4G** | `QA_BASE_URL=http://127.0.0.1:3105 npm run qa:lighthouse` | Writes `docs/carbonos-v3/phase-01a/logs/lighthouse-baseline.json` |
