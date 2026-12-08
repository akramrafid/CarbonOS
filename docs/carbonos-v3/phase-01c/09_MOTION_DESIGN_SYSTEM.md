# Phase 01C — Motion Design System

## 1. Motion Philosophy & Guardrails

CarbonOS motion is **precision-instrument restraint** — closer to scientific optical equipment and Linear's crisp transitions than theatrical marketing animations.

**Non-Negotiable Motion Guardrails:**
1. **Never block LCP or hide critical content:** Hero headlines, hero imagery, and primary data tables render immediately visible on first paint (the legacy 1.48s fullscreen `.ed-loader` splash curtain on `/` was removed in Phase 01C, cutting Mobile LCP from `4,859–6,887 ms` to `1,355 ms`).
2. **GPU-composited properties only:** Animate `transform` and `opacity`; never animate layout-thrashing properties (`width`, `height`, `top`, `left`, `margin`).
3. **Strict `prefers-reduced-motion` compliance:** Global `<MotionConfig reducedMotion="user">` wraps the entire app in `src/components/Providers.jsx`, and `createMotionPreset(..., { reducedMotion: true })` strips all translational/scale offsets to instantaneous opacity transitions (`duration: 0`).
4. **Zero distraction during data work:** No continuous pulsing or bouncing badges inside dense data tables; background timers pause automatically when `document.visibilityState === 'hidden'`.

## 2. Calibrated Duration Scale (`src/styles/tokens.css` & `src/lib/motion.js`)

| Tier | Token (`tokens.css`) | Constant (`MOTION_SCALE`) | Duration | Use Case |
| :--- | :--- | :--- | :--- | :--- |
| Micro | `--motion-micro` | `microMs` | `120 ms` | Button press, focus ring, toggle state, badge update |
| Fast | `--motion-fast` | `fastMs` | `180 ms` | Dropdown menu, tooltip, tab indicator, accordion/disclosure |
| Standard | `--motion-standard` | `standardMs` | `240 ms` | Dialog/modal entry & exit, sidebar rail collapse, card entrance, route transition |
| Deliberate | `--motion-deliberate` | `deliberateMs` | `360 ms` | Chart series transition, geospatial map layer crossfade, drawer slide |
| Cinematic | `--motion-cinematic` | `cinematicMs` | `720 ms` | Reserved strictly for Phase 02 editorial storytelling moments (non-blocking only) |

## 3. Easing Curves

- `--ease-standard`: `cubic-bezier(0.22, 1, 0.36, 1)` (crisp deceleration, zero elastic bounce)
- `--ease-decelerate`: `cubic-bezier(0.16, 1, 0.3, 1)` (entrances, overlays, drawers)
- `--ease-accelerate`: `cubic-bezier(0.4, 0, 1, 1)` (exits, dismissals)

## 4. Standardized 13 Motion Presets (`MOTION_PRESETS` in `src/lib/motion.js`)

1. `buttonInteraction` — subtle scale settle (`120 ms`)
2. `focusFeedback` — crisp focus ring (`120 ms`)
3. `menuTransition` — `4px` y-offset + opacity (`180 ms`)
4. `dialogEntryExit` — `8px` y-offset + `0.98` scale (`240 ms`)
5. `sidebarExpansion` — width/opacity sync (`240 ms`)
6. `tooltipAppearance` — `4px` offset + opacity (`120 ms`)
7. `tabTransition` — panel crossfade (`180 ms`)
8. `accordionExpansion` — smooth disclosure (`180 ms`)
9. `loadingSkeleton` — restrained opacity shimmer
10. `staggeredEntry` — bounded stagger (`<= 40 ms` per item, capped at `8` items max so lists never drag)
11. `pageTransition` — `120 ms` exit / `220 ms` enter, `8px` direction-aware translate (fade-only under reduced motion)
12. `chartUpdate` — `360 ms` series settle
13. `mapLayerTransition` — `360 ms` satellite/SAR crossfade

## 5. Reusable Motion Primitives (`src/components/ui/MotionPrimitives.jsx`)

Built on Framer Motion's tree-shaken `m.*` (`LazyMotion` + `domAnimation` in `Providers.jsx`):
- `MotionSurface`: Applies any named `MOTION_PRESETS` key with automatic reduced-motion collapse.
- `MotionStaggerGroup` / `MotionStaggerItem`: Bounded list entrance capped to avoid latency on large tables.
- `MotionDisclosure`: Accessible collapsible panel for expandable calculation formulas (`HowCalculatedPanel`), audit notes, and filters.
