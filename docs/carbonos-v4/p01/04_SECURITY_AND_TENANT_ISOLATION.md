# 04. Security and tenant isolation

## What was closed

| Defect | Before | Now | Test |
|---|---|---|---|
| **C-07** | One user could read another user's farm diagnoses | Diagnoses, telemetry and projects belong to the signed-in user. Rows from before this change have no owner and are visible to staff only | `test_farmers_cannot_see_each_others_records`, `test_projects_are_private_to_their_owner` |
| **H-12** | Four satellite routers trusted the role and organisation written in a token | Both services read organisation and role from the membership table. Claims in a token are ignored | `test_forged_claims_do_not_grant_a_tenant_a_role_or_operator_rights`, `test_every_dmrv_route_refuses_a_caller_without_a_membership` |
| **H-13** | A public route spent our satellite quota | Deleted. The remaining route needs a session and allows 60 requests a minute | `test_429_rate_limit_exceeded` |
| new | An overlap error named another user's project | The message names nobody | `test_overlap_is_refused_without_naming_the_other_tenants_project` |
| new | Weather error logs held the address with the API key in it | The address is not logged | – |
| new | Alert text from the server was parsed as HTML on the map | Inserted as text | – |
| new | Boundary uploads were read in full before the size was checked | Read with a limit | `test_carbon_security` |
| new | Two real roles were shown as having no access | The web app uses the same role list as the API | `workspaceShell.test.mjs` |

## Every route is tried, not a selection

[`tests/test_esg_cross_tenant_sweep.py`](../../../tests/test_esg_cross_tenant_sweep.py) opens two demonstration organisations. The second one calls **every** route that takes an id, in the address, the query or the body, with the real ids of the first.

- The list of routes comes from the running application. A new route is tested as soon as it exists, and the test fails if nobody states where its id comes from.
- Every record route must answer 404 or an empty list. No answer may contain an id that was not sent.
- Afterwards, all rows of the first organisation are compared with a copy taken before. Nothing may have changed.
- We removed the organisation filter in a temporary copy to see whether the test notices. It does. In that case the database also refused the write, because foreign keys include the organisation.

Two more tests walk through the routes in the same way: every ESG route and every satellite route must refuse a caller without a token or a membership.

## Limits on use

| Limit | Value |
|---|---|
| Bill upload | 15 MB; 5 MB and 5 files in a demonstration workspace |
| Other documents | 20 MB |
| Uploads | 30 a minute for each user |
| Page images | 60 a minute |
| AI questions | 20 a minute |
| New demonstration workspaces | 10 a minute for each address |
| Satellite analysis, prediction, boundary upload | 10 a minute each |

## Still open

| Item | Risk | Phase |
|---|---|---|
| M-06: other ledger routes have no rate limit, and a factor cannot be retired | One signed-in user could slow the service for others | P02 |
| M-20: limits are kept in the memory of one process; sign-in tokens are in browser session storage; the content policy allows inline scripts | Limits are weaker with several processes. A script injection could read a token | P11 |
| M-19: the Compose file claims production mode without an identity provider | Someone may copy it for production. The service itself refuses to start in production without one | P11 |
| Row-level security in PostgreSQL | One missing filter is caught by tests only | P02 |
| Climate Atlas accepts the demonstration session, not the company sign-in | Company users see "sign in first" | P08 |

No outside penetration test has been done. Automated tests do not replace one.
