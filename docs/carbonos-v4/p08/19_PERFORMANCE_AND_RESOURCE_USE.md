# 19. Speed, memory and resources

Measured on the laptop (arm64, 11 processors) with the ten stored images and no network, commit `16e5437`: [measure_observatory.py](evidence/performance/measure_observatory.py), [measure_page.mjs](evidence/performance/measure_page.mjs). Results: [SQLite](evidence/performance/observatory-sqlite.json), [PostgreSQL](evidence/performance/observatory-postgresql.json), [page](evidence/performance/page.json). Other programs ran at the same time (load 4 to 7). A CI machine was two to three times slower in P04.

## What a person feels

| Action | Laptop | Laptop, processor slowed 4 times | Phone size, processor slowed 4 times |
|---|---|---|---|
| Another layer, first time | 29 ms, slowest 87 ms | 52 ms, 111 ms | 56 ms, 108 ms |
| The same layer again | 11 ms | 39 ms | 36 ms |
| Another date | 6 ms | 32 ms | 31 ms |
| Open "Two dates" | 135 ms | 214 ms | 223 ms |
| Open "What changed" | 346 ms | 443 ms | 337 ms |
| Slowest interaction | 88 ms | 120 ms | 104 ms |
| Longest blocking task while opening | 63 ms | 118 ms | 91 ms |
| Blocking tasks while in use | None | None | None |
| Memory for scripts | 15 MB | 15 MB | 14 MB |

The memory figure does not contain images and the drawing memory of the graphics card. These were not measured.

The browser of this test has no graphics card; a program draws the map. In a newly started browser it first compiles its drawing programs, which blocked the page once for 1.5 s. **On a real phone this was not measured.**

## First visit with a slow phone

Slow 4G, processor slowed 4 times, nothing stored:

| | Before | Now | With "save data" in the phone |
|---|---|---|---|
| First satellite image visible | 8.0 s | **4.0 s** | 3.5 s |
| Largest element (LCP) | 0.7 s | 0.7 s | 0.7 s |
| Things that jump | 0 | 0 | 0 |
| Downloaded until then | 1,289 KB | 517 KB | 504 KB |

The LCP value is a text of the page frame, not the image. The time until the image is the honest figure, and **4.0 s is slower than the 3.0 s of the ledger and compliance pages.**

What made it faster:

1. Natural and infrared colours are sent as WebP: 34 KB instead of 416 KB. The colours differ from the exact ones by 1.8 of 255 on average. These two layers are only looked at. **All layers whose colours stand for a value are sent without loss.** No figure is ever read from a picture.
2. The image is shown while the map program is still loading.
3. A phone that saves data gets the image without the map program. Everybody can choose this with "Picture without map".

## The service

| Request | SQLite, median | p95 | PostgreSQL, median | Size |
|---|---|---|---|---|
| Natural colours | 25 ms | 27 ms | 27 ms | 34 KB |
| Plants (NDVI) | 23 ms | 24 ms | 24 ms | 286 KB |
| Usable pixels | 6 ms | 6 ms | 6 ms | 2 KB |
| Change, figures | 130 ms | 138 ms | 132 ms | 1 KB |
| Change, confirmed by a third image | 143 ms | 156 ms | 144 ms | 1 KB |
| Change, picture | 137 ms | 140 ms | 139 ms | 9 KB |
| One place through time | 31 ms | 36 ms | 31 ms | 2 KB |
| **Curve of all dates** | **905 ms** | 944 ms | 906 ms | 3 KB |
| Make a summary | 907 ms | 945 ms | 915 ms | |
| Work a summary out again | 907 ms | 916 ms | 956 ms | |
| Save a field record | 3 ms | 9 ms | 5 ms | |
| Ask for a review | 4 ms | 4 ms | 6 ms | |

| Layers at once | Median | p95 | A second |
|---|---|---|---|
| 4 people | 32 ms | 39 ms | 120 |
| 10 people | 61 ms | 117 ms | 149 |
| 20 people | 101 ms | 177 ms | 170 |

The curve reads all images each time. With 60 images, the most a site can have, it would take about six seconds. Storing the values of each image would solve this; it is left for later because no site has that many.

## The largest site

20,000 ha, a window of 14 × 14 km with 2 million pixels:

| | |
|---|---|
| Open the stored file | 21 ms |
| Natural colours, NDVI | 194 ms, 129 ms |
| Change | 141 ms |
| File | 4.3 MB (repeated test image; a real one is larger) |
| In memory | 19 MB |

## Memory of the service

278 MB before, 416 MB after everything above (PostgreSQL 275 and 448 MB). P07 used 155 to 181 MB. The image programs need the difference. **The hosting plan of P01 has to allow for it.** The cache of opened images is limited to 96 MB.

## A new demonstration workspace

0.9 s, the first one 1.6 s. The ten images add 0.02 s, because their quality is worked out once. P07 needed the same time.

**Fault found, older than P08:** a service process makes one workspace at a time. A visitor who waited for one that was just being prepared then made another one instead of taking it. So a run of visitors cost two workspaces each. Now it is one.

| 12 visitors, one every half second, one process, PostgreSQL | Before | Now |
|---|---|---|
| Median wait | 4.9 s | 3.6 s |
| Longest wait | 10.9 s | 7.8 s |

**Second fault, also older:** visitors who closed the page while waiting were still served. After 12 such visits a real visitor waited 21.4 s; now 1.5 to 1.9 s, because nothing is made for somebody who has left.

**Limit that stays:** one process makes about one workspace a second, on the CI machine one in two seconds. More visitors than that wait. For a talk with one presenter it does not matter. A public link with many visitors at once needs more than one process and PostgreSQL.

## Resources for training and tests

No GPU, no cloud, no paid service. Training and testing of the land-cover model took minutes on the laptop. About 200 image parts, 60 pairs and 40 seasons were read from public archives with pauses between requests.
