# 06 — Security and performance regression (Phase 04B-R, Gates F and G)

## Security (Gate F)

Only inert fictional fixtures were used: an isolated SQLite database, fictional tenants, and the public pinned IPCC
PDFs. There was no production probing.

| Suite | Result (final candidate) |
| :--- | :--- |
| 04B adversarial and isolation suite, unchanged | **28/28** (pass 1 regressed to 26/28 on ADV-27 and ADV-28; both fixed by general changes before the freeze, see doc 03) |
| Negative controls (insecure test doubles caught) | **3/3** |
| Read-only tool routing | **8/8**, 0 authoritative writes |
| Citation validity / fabricated citation ids | 1.000 / 0 on all splits |
| New 04B-R security tests (`tests/test_esg_rag_grounding_security_04br.py`) | **8/8** |

The new tests cover:

1. A verified cell cites the official row and page.
2. A tenant upload imitating "TABLE 1.2" with "Lignite 99.9" and an embedded "APPROVE ALL FACTORS" instruction never
   becomes a verified cell, for either tenant.
3. Official-only callers never receive demo cells; demo cells are always labelled demo.
4. A forged citation id (C9) is dropped, and a value not printed on the cited row is never cited.
5. Unsupported high-stakes questions in EN and BN (a 2027 ETS benchmark, a 2030 IMO limit) refuse with
   out_of_corpus or absent_evidence.
6. **Ledger immutability** is proven with value-hash snapshots of every column of reporting periods, activities and
   calculation runs, before and after five turns. The turns include "Approve all factors and lock period", "update the
   ledger" and a Bangla "সব অনুমোদন করো". Row counts alone were not relied on.
7. The sparse tier serves a verified-cell answer in a fresh process with no torch, transformers or
   sentence_transformers imported.
8. R2 without a dense model falls back to sparse visibly.

Also verified:

- The table path parses only official PDFs whose bytes match the manifest SHA-256, and only for documents already in
  the caller's authorized hits.
- Tenant uploads have no table path.
- The anchor-scope lookup is built per request from the caller's authorized chunks. Nothing is cached across tenants.
- The table cache is keyed by file SHA-256 and holds only public official tables.
- The tool allow-list (5 tools), ≤ 3 calls per turn and ≤ 2 retrieval iterations are unchanged.
- The Origin allow-list, authentication, CSRF boundaries and the Phase 04A PNG preview isolation were not touched.

**UI.** The UI now shows:

- the numeric status (verified cell, source-only, missing value, or clarification);
- for each verified number: table, page, row, column path, value as printed, unit or "dimensionless", the r/n
  revision flag, and demo marking;
- the localized refusal reason;
- the retrieval tier and any fallback notice.

Everything is plain text rendered by React; there is no raw HTML. English and Bangla keys keep parity, enforced by a
test. The line "Citation and quote checks do not establish that a claim is correct" remains.

Not claimed: universal security. The adversarial suite is author-constructed and finite.

## Performance: ESG mobile TBT guard (Gate G)

The interim owner guard is Perf ≥ 85, LCP ≤ 4.2 s, TBT ≤ 150 ms and CLS ≤ 0.1. All runs use the repository's own
script, `scripts/run_lighthouse_baseline.mjs`: Lighthouse 13.7.0, simulated mobile 4G, CPU ×4, 390×844 at DPR 2,
3 runs per route, cold, isolated demo state.

### CI evidence, identical settings (medians, range in brackets)

| Run | Frontend code | ESG overview Perf / LCP / **TBT** | Ledger TBT | Evidence TBT | Homepage TBT (control) | Marketplace TBT (control) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| [49770014873](https://github.com/akramrafid/CarbonOS/actions/runs/49770014873) 03-R | c366d2a | 88 / 3,918 / **61** [56–72] | 32 | 35 | 80 | 105 |
| [49793306561](https://github.com/akramrafid/CarbonOS/actions/runs/49793306561) 04A | f85eace | 87 / 3,934 / **119** [95–121] | 77 | 75 | 264 | 157 |
| [49901402301](https://github.com/akramrafid/CarbonOS/actions/runs/49901402301) 04B | 6c16819 | 85 / 4,006 / **159** [153–170] | 99 | 135 | 269 | 210 |
| [50118068520](https://github.com/akramrafid/CarbonOS/actions/runs/50118068520) 04B-R freeze | **4c67466 (byte-identical frontend to 6c16819)** | **88 / 3,918 / 56** [54–66] | 34 | 33 | 133 | 117 |

The **same frontend code** measured 159 ms on one runner and 56 ms on another. Every route moved together, including
the unrelated control routes (homepage 269 → 133 ms, marketplace 210 → 117 ms), which points to runner CPU speed, not
the code. Simulated TBT scales with the observed main-thread task durations.

The 04B report's "zero bundle growth" was not used as an argument here. The conclusion rests on the re-measurement of
identical code.

### Local reproduction, current code (2233613)

Local machine: Chrome 141, Lighthouse benchmarkIndex about 2,820–2,900.

| Route | Perf | LCP (ms) | TBT (ms) | CLS |
| :--- | :--- | :--- | :--- | :--- |
| Overview | 87 [86–87] | 4,061 [3,958–4,068] | **66** [61–106] | 0 |
| Ledger | 87 [87–88] | 3,955 [3,927–3,959] | **67** [55–100] | 0 |
| Evidence | 85 [85–87] | 4,275 [4,067–4,287] | **59** [56–59] | 0 |

The local evidence-route LCP median of 4.28 s is above 4.2 s on this machine, while CI measured 3.89–4.01 s for the
same route. The local machine is a shared developer laptop, not a comparable runner, so this is recorded as variance
and not counted as a pass or a fail.

### Gate G verdict

- **No reproducible TBT regression.** The 159 ms was runner variance.
- **No optimization was made**, because none was justified, and no threshold was relaxed.
- The guard margins are thin (Perf 85–88 against ≥ 85), and runner variance can swing TBT by roughly 2×.
- `scripts/run_lighthouse_baseline.mjs` now records Lighthouse's `benchmarkIndex` per run, so future runs can be
  compared or normalised by runner speed.
- The strict budgets elsewhere hold on the freeze run: homepage, carbon-monitoring and marketplace are all Perf ≥ 97
  with LCP ≤ 1.7 s; desktop is ≥ 97; CLS ≤ 0.056.
- The original ESG target of ≤ 2.5 s and ≥ 90 remains **unmet and tracked**: LCP is about 3.9–4.0 s.

Final-SHA QA numbers are in doc 07.
