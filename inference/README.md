# Python services

| App | Start | Purpose |
|---|---|---|
| `esg_app:app` | `uvicorn esg_app:app --port 8000` | The ESG service: ledger, bills, factors, reports, Copilot. Light: no PyTorch or satellite packages |
| `main:app` | `uvicorn main:app --port 8000` | Everything in the ESG service, plus the experimental satellite, forest and crop tools |

Install `requirements-esg.txt` for the first, `requirements.txt` for the second. Versions are fixed in `constraints.txt`.

- `/healthz` says the process is running. `/readyz` says it can reach its database and storage.
- Settings are read from the environment. `.env.example` in the repository root lists them.
- `ESG_ACCESS_MODE=protected` needs a sign-in provider. `isolated_demo` gives each visitor a temporary fictional company.
- `capabilities.json` states what works, what is experimental and what was withdrawn. Change it when that changes.
- Database changes: `esg_migrations/` for the ledger, `carbon_migrations/` for the research tools.

No sensor or meter is connected.
