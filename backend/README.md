# Farmer service (Django)

Farmer accounts, saved crop photos with their suggested diagnosis, agronomist reviews, current weather, and draft project records.

- A farmer sees only their own records. Organisation records need a membership.
- A diagnosis is a suggestion from an experimental model, or "not identified".
- There is no payment system, and no credit is issued. The registry summary and export routes answer 410 (withdrawn).

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt -c inference/constraints.txt
.venv/bin/python backend/manage.py migrate
.venv/bin/python backend/manage.py runserver 8001
.venv/bin/python backend/manage.py test farmers_ai national_registry_bridge
```

`DJANGO_SECRET_KEY` is required outside debug mode. See `.env.example` in the repository root.
