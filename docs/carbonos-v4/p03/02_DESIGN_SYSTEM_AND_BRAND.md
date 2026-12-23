# 02. Design system and brand

## Direction

Dark graphite and forest green for the frame, ivory paper for the work, one bright green for the one thing to do next. In both themes the navigation frame is dark: it is the instrument, the page is the document.

The logo artwork reads "CarbonZero" and the product is called CarbonOS. That is the owner's artwork and was not changed. **Decision needed from the owner** before a public launch.

## One source for each decision

| Subject | Rule | File |
|---|---|---|
| Colour | By role (canvas, surface, text, accent, status), dark and light. 74 pairs of text and background are calculated in a test; each has a contrast of at least 4.5:1 | [tokens.css](../../../src/styles/tokens.css), [check_contrast.mjs](../../../scripts/check_contrast.mjs) |
| Type | Eight sizes, none below 12 px | [tailwind.config.js](../../../tailwind.config.js) |
| Fonts | Plus Jakarta Sans for headlines, Inter for the interface, Noto Sans Bengali for Bangla letters; Latin letters and digits are Inter in both languages. JetBrains Mono only for fingerprints and numbers of records | [layout.jsx](../../../src/app/layout.jsx), [tokens.css](../../../src/styles/tokens.css) |
| Corners | 8 px for controls, 12 px for surfaces | tokens.css |
| Motion | 120, 180, 240 and 360 ms. Only opacity and position move. Nothing repeats for ever | tokens.css |
| Scopes | Orange, blue and green, always with the words Scope 1, 2, 3 beside them | tokens.css |

The scope colours were checked with a colour-vision simulation, on both backgrounds:

| | Scope 1 | Scope 2 | Scope 3 |
|---|---|---|---|
| Light | `#C2570C` | `#2563B0` | `#0E8A6D` |
| Dark | `#D08020` | `#4A90E2` | `#1FA57F` |

## One component for each job

Live examples: `/dev/design-system` in a development build. In production the address does not exist.

| Component | Behaviour worth knowing |
|---|---|
| [AppShell](../../../src/components/layout/AppShell.jsx), [NavigationRail](../../../src/components/layout/NavigationRail.jsx), [CommandHeader](../../../src/components/layout/CommandHeader.jsx) | One frame. The rail folds to icons; a phone gets a bar at the bottom and a menu |
| [PageHeader](../../../src/components/ui/PageHeader.jsx) | The only place that writes the main heading |
| [MetricValue, MetricTrend](../../../src/components/ui/Metric.jsx) | A missing value needs words. There is no way to show it as 0 or as a dash without a reason |
| [DataTable](../../../src/components/ui/DataTable.jsx) | A real table. Arrow keys move between rows; on a phone each row becomes a block with its labels |
| [EvidenceDrawer, Dialog](../../../src/components/ui/Dialog.jsx) | The browser's own dialog element: focus stays inside, Escape closes, focus returns |
| [ScopeChart, RangeChart, ProgressSegments, ChartFrame](../../../src/components/ui/charts) | See [06](06_VISUALIZATION_SYSTEM.md) |
| [MapCanvas](../../../src/components/ui/MapCanvas.jsx) | See [07](07_CLIMATE_ATLAS_UI.md) |
| [StatusChip](../../../src/components/ui/StatusChip.jsx) | Shape and word as well as colour |
| [FilterBar](../../../src/components/ui/FilterBar.jsx), [Combobox, DateRangePicker, Input](../../../src/components/ui/Fields.jsx) | The browser's own controls, so a phone shows its own picker. Error messages follow the language of the page |
| [StepFlow](../../../src/components/ui/StepFlow.jsx) | Steps with done, current, blocked and unknown |
| [Loading, Empty, Error, Offline, Permission](../../../src/components/ui/States.jsx) | Five different sentences for five different situations |

Combobox and DateRangePicker are the browser's own select and date fields. A custom list with typing was not built: the lists are short, and the native fields bring their own keyboard and screen reader support.

## What was removed

32 component files without a user, with a twin or replaced: two modals, a drawer, four card types, toasts, skeletons, motion helpers and the old map studio. The library `framer-motion` went with them. `src` has 9,600 lines less than before, texts in two languages included.

Two test files went too, `page_transitions` and `phase7_motion_innovation`. They required the page transition that caused the language defect in [08](08_BILINGUAL_AND_WEBKIT_FIX.md) and the removed motion helpers.

## Rules kept by tests

One primary button in each view. No main heading outside PageHeader. No colour codes in components. No endless animation. No file above 400 lines in `src/views`. No emoji as icons. The older files in `design-system/` describe the previous design; this document replaces them where they differ.
