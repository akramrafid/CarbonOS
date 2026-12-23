# 10. Performance

All figures are from one laptop with a production build and a local service, on commit `d622b27`. **They are not measurements of a hosted system or a real phone.**

## Targets

| Target | Result |
|---|---|
| Largest text visible within 2.5 s on a mobile profile | **Met on 9 of 15 pages. Missed on six workspace sections, at 4.2 to 4.4 s** |
| Layout shift 0.1 or less | Met: highest value 0.042. The browser tests check every route |
| No heavy AI on the accounting pages | Met since `d5e6ac7` |
| First figures on a slow mobile network within 8 s | Met: 5.0 s, three runs |
| 95% of workspace reads within 500 ms with 20 people | Met: 261 ms over all reads; the slowest address 482 ms |
| Service starts within 5 s | Met in P00 (0.8 to 1.1 s); not measured again |

## Page speed

Lighthouse, mobile profile: 1.6 Mbit/s, 150 ms delay, processor four times slower. One run for each page. Raw results: [`lighthouse-mobile-4g.json`](evidence/performance/lighthouse-mobile-4g.json).

| Page | Largest text (LCP) | Layout shift (CLS) | Performance | Accessibility | 2.5 s target |
|---|---|---|---|---|---|
| Home | 1.66 s | 0.000 | 99 | 100 | Met |
| Pilot page | 1.36 s | 0.000 | 100 | 100 | Met |
| Overview | 1.21 s | 0.038 | 100 | 100 | Met |
| Workspace: evidence | 1.51 s | 0.038 | 100 | 100 | Met |
| Workspace: copilot | 1.22 s | 0.038 | 100 | 100 | Met |
| Workspace: organization | 1.51 s | 0.038 | 100 | 100 | Met |
| Workspace: team | 1.22 s | 0.038 | 100 | 100 | Met |
| Workspace: audit | 1.21 s | 0.038 | 100 | 100 | Met |
| Workspace: settings | 1.21 s | 0.038 | 99 | 100 | Met |
| Workspace: periods | 4.35 s | 0.038 | 85 | 100 | **Missed** |
| Workspace: ledger | 4.22 s | 0.040 | 85 | 100 | **Missed** |
| Workspace: factors | 4.34 s | 0.042 | 85 | 100 | **Missed** |
| Workspace: compliance | 4.31 s | 0.038 | 85 | 100 | **Missed** |
| Workspace: metrics | 4.32 s | 0.038 | 85 | 100 | **Missed** |
| Workspace: supply-chain | 4.31 s | 0.038 | 85 | 100 | **Missed** |

**Why six sections miss it.** Their largest text is an explanation inside the panel. The panel is drawn only after the session, the periods and the records have been read, one after the other. We did not shorten the explanations to improve the number, because that would change the measurement and not the wait. The right change is to draw each panel's frame and text at once and fill in the data later. That is part of the P03 loading design.

**What the 1.2 s for the overview does not say.** The largest text there is the page's introduction, which the server sends. The figures come later. The slow-network test measures the figures themselves:

| Step | First figure on a slow mobile network |
|---|---|
| Before | 7.1 s |
| After answers are compressed (`b4fda89`) | 5.0 s |

An earlier version of that test accepted the word "Loading…" as a figure and reported 4 to 5 s. That was wrong. The test now waits for a number.

In P00 the overview had an LCP of 3.76 s.

## Load

20 people read one workspace for 30 seconds, each opening six reads and then waiting one second. Script and result: [`load.py`](evidence/performance/load.py), [`load-20-people.txt`](evidence/performance/load-20-people.txt).

| Read | Median | 95% within | Slowest |
|---|---|---|---|
| All (2,766) | 20 ms | 261 ms | 903 ms |
| Month-by-month coverage | 48 ms | 482 ms | 903 ms |
| 200 records | 44 ms | 285 ms | 521 ms |
| Calculation | 35 ms | 199 ms | 323 ms |

There were no errors. An earlier run gave 161 ms for 95% of all reads. The coverage read is close to the limit; P02 or P11 should look at it before more people use one workspace. The database was SQLite, so PostgreSQL will behave differently.

## Memory of the accounting service

| Moment | Memory |
|---|---|
| After start | about 100 MB |
| After 29 workspaces | 119 MB |
| After the load test | 130 MB |
| After a bill and 40 page images | 147 MB |
| After opening the Copilot page, before the fix | 1,748 MB, and no answers for 6 seconds |
| After opening the Copilot page now | 123 MB |

The first question to the Copilot on a Mac still loads a language model and uses about 4 GB. The hosted image does not contain that model. This belongs to P04.

## Not evaluated

- A hosted service, a real phone, and a real mobile network
- 2% packet loss
- More than 20 people at once
- Long running times
