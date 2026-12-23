# 15. Hand-over to P03

**P03 has not been started.**

## Left for P03

| Item | Where |
|---|---|
| Six workspace sections draw their text after all data has arrived: 4.1 to 4.5 s on a slow phone | Periods, ledger, factors, compliance, metrics, supply chain |
| Disclosure coverage panel is in English in Bangla mode | `compliance` section |
| A base-year change shows "—" as its effect after it was applied | Periods, base-year panel |
| The page for base year is long; three people-dependent steps deserve their own view | Periods |
| In WebKit, one of 14 CI runs showed the page in English after a reload although Bangla had been chosen. The cause is not known: either the click right after a theme change was lost, or the saved choice was. See [13](13_FULL_REGRESSION_AND_CI.md) | Header, `src/i18n.js` |

## Rules P03 must keep

1. **No calculation in the browser.** If a page needs another sum, the service returns it.
2. `UNKNOWN`, "no record" and "not recorded" are not zero, and must not look like zero.
3. The ± needs its reason beside it. Never print more decimals than the service sends.
4. A figure from synthetic data stays marked as synthetic, also in charts and exports.
5. "Internally verified and independently implemented—not externally assured" must not become "verified" or "certified" anywhere.
6. Decisions need a second person. The page shows who can decide; the service enforces it.
7. New texts in English and Bangla, and `npm run check:claims`.
8. `src/views` allows 400 lines for each file.

## Rules for anybody who touches the ledger

1. A changed figure means a new methodology version. Freeze a locked report before the change; the three frozen reports are never regenerated.
2. New tables with customer data go into `tenancy.OWNED`, with a policy in a new migration.
3. A new write that can change a report starts with `_serialize`.
4. A new route that takes an identifier goes into `test_esg_cross_tenant_sweep`.
5. Each calculating file has its own mutation score in CI, at least 80 %. Tests that need a database do not count for it.

## Left for other phases

| Item | Phase |
|---|---|
| Roles on a real server, start of the containers, monitoring, backups | P11 |
| Checksum of the audit chain kept outside the database | P11 |
| M-19: the compose file needs an identity provider and a volume for uploaded files | P11 |
| Satellite tables have no row-level security | P08 or P11 |
| Charge of each cooling unit, so that replacing one is not read as "no change" | When a real register needs it |
| Biomass model | P08 |

## Needed from people

| Need | For |
|---|---|
| Approved Bangladesh grid factor with its document (B-05) | Every real report for Bangladesh |
| Fluent Bangla review, now including the P02 texts | P01 gate and P03 |
| A person outside the project who checks the method | Any claim beyond "internally verified" |
| The five owner actions of P01 | [14](14_P02_ACCEPTANCE_REPORT.md) |
