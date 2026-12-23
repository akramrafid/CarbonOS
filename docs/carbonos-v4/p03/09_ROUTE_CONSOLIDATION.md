# 09. Routes

| | Before | After | Limit |
|---|---|---|---|
| Page files | 29 | **28** | 32 |

A test counts them and checks that every redirect leads to an existing page: `tests/js/pageTitles.test.mjs`.

## Pages

| Group | Addresses |
|---|---|
| Public | `/`, `/solutions`, `/technology`, `/how-it-works`, `/pilot`, `/bangladesh-pilot` |
| Applications | `/sectors/` with `rice-methane`, `brick-kilns`, `clean-cookstoves`, `mangrove-carbon`, `solar-irrigation`, `waste-to-energy` |
| Company | `/company/` with `about`, `trust`, `framework-docs`, `api-docs`, `careers`, `privacy`, `terms` |
| Workspace | `/platform/esg` with 13 sections as `?section=`, and `/platform/esg/callback` for signing in |
| Experimental | `/carbon-monitoring`, `/farmers-ai` |
| Status | `/forbidden`, and one page for each retired address |
| Development | `/dev/design-system`, not found in production |

`/pilot` describes how a pilot works for one company. `/bangladesh-pilot` is the proposal to the ministry, with sources. They have different readers and both stay.

## Redirects

| From | To |
|---|---|
| `/esg` | `/platform/esg` |
| `/unauthorized` (new) | `/forbidden` |
| `/platform/saas`, `/demo-showcase` | `/platform/saas-dashboard`, the notice of a retired page |
| `/carbon-registry` | `/platform/carbon-registry`, the notice of a retired page |
| `/farmers-ai/camera`, `/farmers-ai/result` | `/farmers-ai` |
| `/harvestguard/risk-analysis/…` | `/harvestguard/risk-map`, the notice of a retired page |
| `/editorial.html` | `/` |

They are temporary redirects, so an address can be used again later.

## Retired pages

13 old addresses lead to one notice that says why the page is gone and what the state of that capability is. Their pages showed invented projects, credits and payouts, and were removed in P01. They are not in any menu. Forecasting, supplier automation, credit issuance and reduction planning are named as planned, never as working.

Every page has its own title in the browser tab, in both languages.
