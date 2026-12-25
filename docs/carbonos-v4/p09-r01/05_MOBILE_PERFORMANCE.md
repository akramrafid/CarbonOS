# 05. Speed on a slow phone

**Goal: the largest element within 2.5 s. Met: 0.69 s in the slowest of 55 openings. Before: up to 3.06 s.**

Same program and same conditions as in P09: 390 × 844 points, processor four times slower, 150 ms delay, 200 kB/s down, 94 kB/s up, empty cache, production build on one laptop. Each view was opened eleven times, one after another, and nothing was left out. [Before](evidence/page-speed-before.json), [after](evidence/page-speed-after.json), [program](evidence/page_speed.mjs).

## Largest element, milliseconds

| View | Before: middle / 75 % / worst | After: middle / 75 % / worst |
|---|---|---|
| Facility | 688 / 700 / 700 | 660 / 664 / 672 |
| Meter | 680 / 684 / 696 | 660 / 664 / 672 |
| **Devices** | **2,972 / 2,984 / 2,996** | **660 / 672 / 676** |
| **Incidents** | **2,980 / 2,996 / 3,060** | **676 / 680 / 684** |
| Comparison | 692 / 696 / 712 | 672 / 680 / 688 |

## When the figures are there, milliseconds

The largest element is a sentence of the page's head. It says nothing about when somebody can work. This is the honest figure:

| View | Before: middle / 75 % / worst | After: middle / 75 % / worst | Middle, sooner by |
|---|---|---|---|
| Facility | 3,615 / 3,643 / 4,190 | 3,034 / 3,103 / 3,175 | 0.6 s |
| Meter | 3,616 / 3,623 / 3,656 | 2,883 / 2,911 / 3,126 | 0.7 s |
| Devices | 3,623 / 3,638 / 3,643 | 2,830 / 2,841 / 3,092 | 0.8 s |
| Incidents | 3,495 / 3,522 / 3,623 | 2,888 / 2,898 / 3,114 | 0.6 s |
| Comparison | 3,628 / 3,633 / 3,637 | 2,824 / 2,830 / 2,836 | 0.8 s |

**The figures still need about three seconds on such a phone.**

## Where the goal was met, and why

Part of the gain is a shorter text. In two views the largest element was a paragraph that explains the invented factory and arrived late. It now has one line where it had three, and is no longer the largest element. The rest of the gain is real work, and it shows in the second table:

| Looked at | Found | Done |
|---|---|---|
| Order of requests | Page, then script of the view, then figures: three rounds after another | The script and the figures of the open view are asked for together with the page (`workspaceStart.js`) |
| Hint for the script | It never worked, because the build knows only what the page names itself | One list of views that the page names directly (`views.jsx`) |
| Drawing twice | The early script and the view were two components, so a placeholder came back and stayed for 0.3 s | One component |
| Blocking of the main program | 7 to 17 ms before | 0 ms |
| Size | 464 to 491 kB before | 472 to 499 kB. **Not smaller**, because the new functions came in |
| Charts | Drawn as plain SVG by the page | Nothing to gain |
| Fonts | Part of the page, no jump | Nothing to gain |
| Amount of readings | The page asks for hours, not for minutes | Nothing to gain |
| Movement of the layout | 0 | 0 |

What remains is the arrival of about 285 kB of program over the slow line, which ends after some 2.7 s. Only a smaller program or a page drawn on the server would change that. Both reach far beyond these five views and were not started.

## The service

| One month of one meter with minute values, 4.3 million readings | Middle | 95 % | Limit |
|---|---|---|---|
| Report, as the restricted role of the service | 299 ms | 322 ms | 500 ms |
| The same for a person limited to a facility | 304 ms | 329 ms | 500 ms |
| The experimental rule, a request of its own, only where switched on | 1,161 ms | 1,192 ms | none set |

During this work the report was at first **slower than allowed** (559 ms), because the new experimental rule ran inside it. It was found by this measurement and separated. [Numbers](evidence/access-speed.json). The measurement with 60 million readings from P09 was not repeated.
