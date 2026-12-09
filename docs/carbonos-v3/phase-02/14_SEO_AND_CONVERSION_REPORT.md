# 14 — SEO and Conversion Report

## 1. Metadata

| Item | Implementation |
| :--- | :--- |
| Canonical origin | `SITE_URL` in `src/lib/site.js`: `NEXT_PUBLIC_SITE_URL` if set (https or localhost only), otherwise the only deployment verified in the repository, `https://carbon-os-beta.vercel.app`. Replaces three conflicting hosts found in the repo (`carbon-os-beta.vercel.app` in layout, `carbonzerobd.com` in SEO docs, `carbonos.com.bd` in the old static sitemap/robots) |
| `metadataBase`, application name | `src/app/layout.jsx` |
| Titles | `/`: "CarbonOS \| The Climate Intelligence Operating System"; `/solutions`: "Solutions \| CarbonOS"; `/pilot`: "Request a Pilot \| CarbonOS"; other routes keep their titles via the existing template |
| Descriptions | Per page, factual (no statistics, no certification language) |
| Canonical URLs | `alternates.canonical` on `/`, `/solutions`, `/pilot` |
| Open Graph / Twitter | `og:site_name`, locale, type, URL, title, description; `summary_large_image` card |
| Social image | `public/og/carbonos-og.png`, 1200×630, 59 KB, rendered from the hero globe; states it is an illustration |
| Structured data | **None added.** No verified organisation details exist (legal name, address, and CarbonZero vs CarbonOS naming are unresolved), and the only injection path needs `dangerouslySetInnerHTML`, which the frontend design contract blocks. No ratings, reviews or statistics are published anywhere |
| Image alt text | Tour screenshots: "Screenshot of {route} — {area}"; decorative SVG (globe, pillar diagrams) is `aria-hidden` with text captions; the map has a named `role="img"` plus a full text summary |

## 2. Sitemap and robots

- `/sitemap.xml` (`src/app/sitemap.js`): `/`, `/solutions`, `/pilot`, `/how-it-works`, `/technology`, seven `/company/*`
  pages, six `/sectors/*` pages. The enterprise workspace and `/dev/*` are not listed.
- `/robots.txt` (`src/app/robots.js`): `Allow: /`; `Disallow: /dashboard/, /platform/, /api/, /dev/` (the previous rules
  plus `/dev/`); `Sitemap:` on `SITE_URL`.
- `/dev/design-system` returns **404** on `next start` (verified in this phase) and carries `robots: noindex`.
- Verified by `phase02-marketing.spec.ts` › "robots and sitemap describe only public routes".

## 3. Heading semantics

Exactly one `h1` per public route (asserted by `page-hierarchy.spec.ts`, which now includes `/solutions` and `/pilot`);
sections open with `h2` and use `aria-labelledby`.

## 4. Conversion pathways

| Action | Where | Destination | Behaviour |
| :--- | :--- | :--- | :--- |
| **Explore CarbonOS** (primary) | Hero | `#demo` | Scrolls to the interactive demo |
| **Request a Pilot** | Hero, Navbar, mobile drawer, conversion band, footer | `/pilot` | Real page |
| **Explore the Platform** | Conversion band | `/platform/esg` | ESG workspace (demo mode without a session) |
| View methodology | Conversion band, methodology section | `/company/framework-docs` | Existing page |
| Explore the demonstration | Conversion band, `/pilot` | `/#demo` | — |
| Contact the team | Conversion band | `/pilot#contact` | Contact status section |
| Sign in | Navbar, drawer, conversion band | `/platform/esg` | Existing workspace sign-in |
| Workflow links | Industries, `/solutions` | `/solutions#…`, `/platform/esg`, `/platform/saas-dashboard`, `/carbon-monitoring`, `/farmers-ai` | Real routes |

Every internal link on `/`, `/solutions` and `/pilot` is requested by `phase02-marketing.spec.ts` › "every internal link
on the public pages resolves" and must return HTTP 200.

## 5. Pilot request: honest by construction

- Local validation (required name, work email, organisation and goals; length limits; organisation type from an
  allowlist), an error summary with links to the fields, then a **plain-text brief** the visitor can copy or download.
- **Nothing is transmitted**: no `fetch`, beacon or form post. The result screen says "Nothing has been sent" and the
  brief ends "has not been sent by the website". The E2E test records every non-GET request during submission and
  requires none.
- **No contact address is invented.** None is confirmed in the repository (`footer.config.js` keeps `email: null`; the
  old landing used three unconfirmed `@carbonzerobd.com` addresses). The page says so and offers "Open in your email
  app" only when the owner sets `NEXT_PUBLIC_PILOT_CONTACT_EMAIL` (validated; `mailto:` built with an encoded,
  code-point-safe body).
- The previous `RequestDemoModal` (fake "success" plus mailto to an unconfirmed address) is removed.

## 6. Owner actions to complete conversion

1. Confirm a public contact address; set `NEXT_PUBLIC_PILOT_CONTACT_EMAIL` and add it to `footer.config.js`.
2. Confirm the canonical production domain and set `NEXT_PUBLIC_SITE_URL`.
3. For lead capture, add an authenticated, rate-limited endpoint; keep the "nothing has been sent" copy until it
   actually sends.
