# 13 — Organization, Facilities and Administration (Task M)

| Capability | API | UI | Authorization evidence |
| :--- | :--- | :--- | :--- |
| Organisations | `POST/GET /api/esg/organizations` | Organization section | `test_tenant_isolation.py` |
| Facilities | `POST/GET /api/esg/facilities`, ownership history | Organization section | `test_esg_authorization.py` |
| Reporting periods | create, calculate, lock, restate, restatement requests | Periods section | `test_esg_ledger.py`, `test_esg_restatement.py` |
| Members | invite (verified e-mail), accept, role change, remove | Team section (admin only) | `test_esg_members.py`: no privilege escalation, last owner protected, no cross-org changes, changes audited |
| Audit history | `GET /api/esg/audit-events` | Audit section (review only) | permission enforced server-side |
| Role visibility | — | Settings section lists the role's permissions | UI only; API enforces |
| Account preferences | — | Language and theme | local preferences |

**Not implemented and not pretended**: organisation profile editing, facility edit/delete, member self-service
profile. No button performs these. The Atlas settings tab had two inert controls (a "Tier 3 (Active)" select and an IoT
cross-validation checkbox wired to nothing); they were replaced by a read-only statement (`55afd23`).

UI visibility never substitutes for authorization: hidden sections still return 403 from the API for a direct call, and
Phase 03 did not widen any role.
