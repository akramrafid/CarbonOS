# 08 — Climate Atlas Preview

A lightweight **static** geographic explainer (`#atlas`), not a live map. Files: `geo/AtlasMap.jsx` (server SVG),
`home/AtlasPreview.jsx` (client controls), geometry from `scripts/build_marketing_geography.py`.

## 1. Content

| Layer | Data | Notes |
| :--- | :--- | :--- |
| National boundary | Natural Earth 1:50m Bangladesh, plus India, Myanmar, Bhutan, Nepal for context | Public domain |
| Major rivers | Natural Earth 1:10m centrelines named Ganges, Brahmaputra, Tista | Shown as Ganges (Padma), Brahmaputra (Jamuna), Teesta. The Meghna is **not drawn**: it is not in that dataset |
| Graticule | 1° meridians 88–92°E, parallels 21–26°N, labelled | Equirectangular, longitude scaled by cos 23.7° |
| Cities | Dhaka, Gazipur, Savar, Narayanganj, Chattogram, Khulna, Rangpur, Rajshahi, Sylhet (gazetteer, 0.01°) | Translated HTML labels; Dhaka-cluster satellites unlabelled to avoid overlap |
| Focus areas | Sundarbans mangrove belt; Dhaka–Gazipur–Savar industrial belt; Rangpur and the northwest; Chattogram port and industry | Markers on city points; the Sundarbans marker is an approximate centre and says so |

Each focus area shows its workflow, applicable data sources and a caution line.

## 2. Status and honesty

| Row | Value |
| :--- | :--- |
| Connectivity | Not connected — static preview |
| Observation timestamp | None loaded |
| Provenance | Reference geography (Natural Earth, public domain) |
| Model readiness | No estimate shown here |

No telemetry, values or timestamps are fabricated. Live satellite queries stay at `/carbon-monitoring` ("Open the live
Climate Atlas", with the note that it needs the backend and Copernicus credentials).

## 3. Cost and credentials

No map library, tiles, network requests or API keys on the homepage (MapLibre/Leaflet not imported; no Google Maps).
Path data (~38 KB) is rendered into the server HTML; the client imports only the 906-byte `atlasPoints.js`. The SVG is
itself the deterministic fallback.

## 4. Interaction and accessibility

- Focus area: native radio group in `fieldset`/`legend`.
- Layers: native checkboxes; hiding via `opacity`/`visibility` transitions on `data-*-hidden` attributes.
- Map: a `role="img"` layer named "Map of Bangladesh with major rivers and focus areas" and described by a summary of
  everything drawn ("No measurements or live observations are displayed"). Clickable markers sit outside the image role,
  `aria-hidden`, out of the tab order; the radio group is the accessible control.
- Region detail updates in a polite live region.

E2E: selecting Sundarbans updates the detail, unchecking rivers sets `data-rivers-hidden="true"`, status says "Not
connected", the map image is exposed with its name.
