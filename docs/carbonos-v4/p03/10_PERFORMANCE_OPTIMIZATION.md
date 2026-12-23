# 10. Performance

Target for a phone: largest content (LCP) in 2.5 s or less, layout shift (CLS) of 0.1 or less.

## Result

| Page | LCP before | LCP now | CLS before | CLS now |
|---|---|---|---|---|
| Reporting periods * | 4.29 s | **1.66 s** | 0.038 | 0.001 |
| Ledger * | 4.29 s | **1.66 s** | 0.040 | 0.000 |
| Emission factors * | 4.30 s | **1.66 s** | 0.042 | 0.000 |
| Compliance * | 4.46 s | **1.07 s** | 0.038 | 0.000 |
| Metrics * | 4.14 s | **1.21 s** | 0.038 | 0.028 |
| Supply chain * | 4.30 s | **1.66 s** | 0.038 | 0.027 |
| Command Center | 1.51 s | **1.66 s** | 0.038 | 0.003 |
| Evidence | 1.51 s | **1.66 s** | 0.038 | 0.000 |
| Copilot | 1.51 s | **1.66 s** | 0.038 | 0.000 |
| Organisation | 1.51 s | **1.21 s** | 0.038 | 0.000 |
| Team | 1.51 s | **1.21 s** | 0.038 | 0.000 |
| Audit trail | 1.51 s | **1.66 s** | 0.038 | 0.000 |
| Settings | 1.51 s | **1.21 s** | 0.038 | 0.000 |
| Homepage | 1.66 s | **1.66 s** | 0.000 | 0.000 |
| Pilot page | 1.36 s | **1.21 s** | 0.000 | 0.000 |
| Climate Atlas | not measured | **1.36 s** | – | 0.011 |

\* One of the six slow sections from the hand-over. **All six are below 2.5 s.** The slowest single run of any page took 1.67 s.

Pages that were already fast stayed about the same: some are 0.3 s faster, some 0.15 s slower.

Conditions: Lighthouse, production build on the engineering laptop, page and service on the same computer. The phone is simulated: 1.6 Mbit/s, 150 ms delay, processor four times slower. Median of three runs. Measured on `4d9dd7c`; the later commits change two widths and the page for unknown addresses. Other programs were running on the laptop. Before: P02 on the same laptop with the same limits, one run ([file](../p02/evidence/performance/lighthouse-mobile-4g.json)). After: [file](evidence/performance/lighthouse-mobile-4g.json).

**These are laboratory values.** Real phones and a real server at a distance were not measured, because nothing is deployed.

## LCP is not the whole truth

A page can meet the target by showing a heading while the figures are still missing. The brief forbids exactly that. So a second measurement notes **when the first real row or figure is on the screen**:

| Section | P02 | P03 | Earlier by |
|---|---|---|---|
| Command Center | 4.9 s | **2.8 s** | 2.0 s |
| Ledger | 4.4 s | **2.9 s** | 1.5 s |
| Emission factors | 4.5 s | **2.7 s** | 1.7 s |
| Reporting periods | 4.9 s | **3.2 s** | 1.7 s |
| Compliance | 4.2 s | **2.7 s** | 1.4 s |
| Metrics | 4.2 s | **2.7 s** | 1.5 s |
| Supply chain | 4.4 s | **2.8 s** | 1.6 s |
| Evidence | 4.3 s | **2.8 s** | 1.6 s |

Both versions were built and measured on the same day, on the same laptop and with the same script ([values](evidence/performance/first-figure.txt), [script](../../../scripts/measure_first_figure.mjs)), median of three runs. The network is really slowed down here, while Lighthouse calculates it.

So the figures arrive 1.4 to 2.0 seconds earlier, and still after about three seconds on this connection: they need a session, reference data and the answer of the section. Until then the visitor reads the heading and the introduction of the section, which are its own text. The page says that data is loading and shows no placeholder figure.

In the same measurement, Supply chain and Evidence give 2.5 s for the largest content although their introduction is on the screen after 0.7 s. The same sentence is drawn again, slightly larger, when the data arrives, and the browser counts the later moment.

## Why it was slow

Network traces of the six sections showed five waits in a row:

| # | Wait | Fix | Commit |
|---|---|---|---|
| 1 | All scripts first, then the session, then the reference data, then the section | A small script inside the page asks for session and reference data while the other scripts are still coming | `0ab163d` |
| 2 | The code of a section was requested only after the session | Requested with the page | `0ab163d` |
| 3 | A new demonstration workspace was built while the visitor waited | The service keeps one ready | `aa67aa4` |
| 4 | Two requests one after the other for the latest calculation | One answer | `2309bb7` |
| 5 | Both languages and the Bangla font on every page | One language; the Bangla font only on Bangla pages | `1fd3a3e`, `7c66ee0` |

The heading and introduction of a section do not depend on data and are now part of the first answer of the server (`5025d3e`). That is why LCP fell more than the time to the first figure.

| Downloaded before the first figure | Before | After |
|---|---|---|
| Scripts | 336–346 KB | 243–256 KB |
| Fonts | 216 KB | 111 KB |

## Layout shift

Text that arrives later has its place from the first frame: the rail, the demonstration notice, the filters, the total with its range, tables. The limit of 0.1 is part of the test of every page.

### The Bangla font

On Linux in CI the workspace in Bangla moved by 0.23. The laptop never showed it. A page was first drawn with the Bangla letters of the system and changed to our font when it arrived. On a Mac both are nearly equally wide, on Linux they are not.

| Bangla on a phone, same limits as above | First drawing | Movement |
|---|---|---|
| Page waits for the font | 2.8–3.0 s | 0 |
| **Page keeps the letters it was drawn with (chosen)** | **0.8–1.0 s** | **0 to 0.007** |

The font is requested early, so it is usually there in time. If it is not, the reader sees the Bangla letters of the own device until the next page is loaded. After a click on "বাংলা" the page waits for the font for at most one second. Commit `8088350`.

## Not done, and why

- **No answer of the service is kept in the browser between visits.** Figures could be old, and data of a customer would stay on a shared computer.
- **No figure before it is known**, not even greyed out.
- **The map** loads only on the atlas page. There it keeps a slow phone processor busy for about two seconds (total blocking time 2.16 s, Lighthouse score 71). The text and the list of places are readable before. A lighter map is a task for later.
