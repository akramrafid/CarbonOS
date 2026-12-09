# 09 — Motion and Interaction Report

## 1. Architecture

- **CSS first.** All Phase 02 motion is in `src/components/marketing/marketing.css`, uses the Phase 01C duration and
  easing tokens, animates only `transform`, `opacity`, `stroke-dashoffset` and `offset-distance`, and sits inside
  `@media (prefers-reduced-motion: no-preference)`; with reduced motion requested, none of it is defined.
- **No JavaScript animation loop, no new library.** The shared framer-motion route transition (Phase 01C) is unchanged
  and still governed by `MotionConfig reducedMotion="user"`.
- **Nothing essential hidden.** The H1 and lead never animate; the scroll reveal moves elements but never changes their
  opacity; without scroll-driven animation support nothing animates.
- **No scroll hijacking**, parallax, cursor-following effects or continuously running background loops.

## 2. Inventory

| Element | Technique | Timing | Iterations | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| Orbital tracks | SVG `stroke-dashoffset` (`pathLength="1"`) | 2.4 s, delays 0.35 / 0.6 s | once | Draws the observation context |
| Satellite marker | CSS motion path, `offset-distance` 0 → 31 % | 9 s from 1.2 s | once, then rests | Observation passing over the region |
| Dhaka ping | scale + opacity | 2.4 s | 3 | Points where the story narrows, then stops |
| Hero CTA row, proof points, rail | `cos-rise` translate + opacity | 720 ms, stagger 0/90/180 ms | once | Entrance after the H1 has painted |
| Section rows (problem, pillars, industries) | `animation-timeline: view()`, translateY 28 px → 0 | scroll-linked | per scroll | Progressive reveal without hiding content |
| Methodology connector | SVG line drawn on a `view()` timeline | scroll-linked | per scroll | The pipeline as one chain |
| Demo stage change | `cos-enter` | 360 ms | per change | Document-to-ledger transition |
| Evidence boxes | scale 0.96 → 1 + opacity | 360 ms | per stage | Field being read |
| Preprocess scan line | full-height layer, translate 0 → 100 % | 1.8 s | once per visit | Explains page reading |
| Atlas layers / focus marker | opacity + visibility / size transition | 240 / 300 ms | per toggle | Geospatial layer transition |
| Product tour panel | `cos-enter` | 360 ms | per tab | Tour transition |
| CTA arrows | translateX 3 px on hover and focus-visible | 180 ms | per hover | CTA feedback |
| Nav hash links | `scrollIntoView` smooth, `auto` under reduced motion | browser | per click | Navigation |

## 3. Interaction patterns

| Interaction | Pattern | Keyboard | Touch |
| :--- | :--- | :--- | :--- |
| Bill-to-carbon stages | WAI-ARIA tabs (horizontal) + Prev/Next | Left/Right (wrap), Home, End; Up/Down scroll the page | Tap; track scrolls < 1024 px |
| Product tour | WAI-ARIA tabs (vertical on desktop, strip on phones) | All arrows, Home, End | Horizontal strip on phones |
| Atlas | Native radios and checkboxes | Native | 44–48 px targets |
| Pilot form | Native fields; focus to error summary, to the result heading, and back to the form heading after "Edit answers" | Native | 44 px controls |

Every hover state has a `:focus-visible` equivalent; nothing is available on hover only.

## 4. Cleanup

CSS animations are finite and leave no timers. The only async effect (invoice SHA-256) uses a cancellation flag and
handles missing Web Crypto inside the promise chain. Phase 02 components create no observers, intervals or animation
frames.

## 5. Verification

`phase02-marketing.spec.ts` › reduced motion: with `reducedMotion: 'reduce'` the orbit's `animation-name` is `none`;
with `no-preference` it is `cos-draw`; reveal elements have opacity 1 in both. Demo keyboard behaviour (End,
ArrowRight wrap, focus) and the pilot focus return are asserted in the same spec.
