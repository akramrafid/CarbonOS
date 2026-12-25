# 04. Premium UI design direction: Climate Observatory

## 1. Where the interface stands

The public home page is strong. The rest looks like several products joined together. We measured 32 routes in five configurations; the data is in [`evidence/route_metrics.csv`](evidence/route_metrics.csv) and contact sheets are in [`evidence/screens/`](evidence/screens/).

| Measure | Result | Target |
|---|---|---|
| Text elements below 12 px | 1,211 of 3,975 (30%), desktop light theme | 0 for content |
| Font sizes on one page | Up to 17 (home) | 8 |
| Bordered cards on one page | 47 (marketplace), 34 (SaaS) | 12 or fewer |
| Page height, desktop | 12,456 px (home) | 8,000 px or less |
| Page height, phone | 22,187 px (home) | 12,000 px or less |
| Horizontal overflow, 320 to 2560 px | None | Keep at none |
| Use of a 2560 px screen | Content stops near 1,280 px | Workspace uses the full width |
| `!important` in `src/index.css` | 252 | Fewer than 20 |
| Arbitrary hex colour classes | 77 | 0 |
| Accessibility scan (axe) | Desktop: clean on home, marketing and workspace, with failures on seven app routes. Mobile: also factors and API docs | Clean everywhere |

![Home and command center](evidence/screens/01_home_command_center.jpg)

![How It Works, impact and technology pages](evidence/screens/04_demo_impact_howitworks_technology.jpg)

## 2. What to keep

- The dark globe opening on the home page, and its honest copy
- The seven data classes and the statement of where verification stops
- "Not calculated" and "Not recorded" instead of a zero or an invented value
- Provenance badges and status chips
- The visible role for each step of approval
- The existing token architecture in `src/styles/tokens.css`

## 3. The idea

**An observatory shows what was measured, how, and how sure we are.** Three rules follow:

1. **Evidence is one click away.** Every figure opens its source, factor, approver and version.
2. **Uncertainty is part of the picture.** Ranges are drawn. Modelled values look different from measured ones.
3. **Quiet by default.** Colour carries meaning. Motion explains change. Nothing glows for decoration.

We borrow discipline, not appearance:

- **Linear:** [themes from three inputs](https://linear.app/now/how-we-redesigned-the-linear-ui) (base, accent, contrast)
- **Stripe:** [perceptually even colour steps](https://stripe.com/blog/accessible-color-systems) with predictable contrast
- **Vercel:** [a strict grid](https://vercel.com/design.md), with monospace only for codes and IDs
- **Palantir:** [about ten components per view](https://www.palantir.com/docs/foundry/workshop/application-design-best-practices), few top-level items, filters on the left, detail in drawers

## 4. Design system

### Colour

Keep "Obsidian Forest" (dark) and "Editorial Ivory" (light). Green means the brand or the primary action, never "good".

The current scope colours fail: Scope 2 and Scope 3 are nearly identical. These replacements passed the lightness, chroma, colour-blind separation, normal-vision and contrast checks on our surfaces:

| Series | Light, on `#FFFFFF` | Dark, on `#11231D` |
|---|---|---|
| Scope 1 | `#C2570C` | `#D08020` |
| Scope 2 | `#2563B0` | `#4A90E2` |
| Scope 3 | `#0E8A6D` | `#1FA57F` |

Blue and green are close for people with tritan colour blindness (light 6.9, dark 3.4), so scopes always carry a direct label as well.

Status colours (approved, needs review, blocked, not available) are separate from chart colours and always appear with an icon and a word.

**Data class styling:**

| Data class | Line or fill |
|---|---|
| Measured | Solid |
| Calculated from approved data | Solid, with source badge |
| Modelled or forecast | Dashed line, interval band |
| Illustrative | Hatched, with the word "Illustrative" in the figure itself |
| Not available | Empty state with the reason and next action |

### Typography

| Role | Size | Use |
|---|---|---|
| Display | 44–84 px | Home page only |
| H1 | 30–44 px | One per page |
| H2 | 23–32 px | Section |
| H3 | 18–22 px | Panel |
| Body | 16–17 px | Reading text |
| Interface | 14 px | Tables, controls, navigation |
| Caption | 12 px | The minimum. Notes only |
| Data | 14 px, tabular figures | Numbers and units |

- Plus Jakarta Sans for display, Inter for interface, Noto Sans Bengali for Bangla, JetBrains Mono for hashes and IDs only.
- Bangla gets line height of at least 1.6, no letter spacing, and no uppercase style.

### Space, shape and depth
4 px base; panels use 16 or 24 px. Radius 8 px for controls and 12 px for panels. Borders separate areas; shadow is reserved for things that float. No card inside a card.

### Layout

| Width | Layout |
|---|---|
| 320–767 px | One column, bottom sheet for detail, tables become labelled rows |
| 768–1279 px | Collapsed navigation rail, one main column |
| 1280–1919 px | Navigation, 12-column canvas, detail drawer |
| 1920 px and up | Navigation, canvas, and a permanent evidence panel. Reading text stays within 75 characters |

### Components

One implementation each. Replace the duplicates listed in [01](01_FULL_SYSTEM_AUDIT.md).

`PageHeader`, `MetricValue` (value, unit, range, data class, period), `EvidenceDrawer`, `DataTable`, `ScopeChart`, `RangeChart`, `MapCanvas`, `StatusChip`, `EmptyState`, `StepFlow`, `Dialog`, `FilterBar`.

- **Tables:** sticky header, right-aligned tabular numbers, unit in the header, keyboard row focus, column choice, and virtual scrolling above 200 rows.
- **Charts:** one axis, direct labels for up to four series, a table view, a tooltip reachable by keyboard, and the source below.
- **Maps:** MapLibre only, retiring Leaflet. A muted base map, a sequential single-hue scale, visible acquisition date and cloud cover, and a list alternative for every map.
- **Dialogs:** one focus-managed primitive. The app now has 24 files with dialogs or drawers.

### Motion

| Token | Duration | Use |
|---|---|---|
| Micro | 120 ms | Press, hover |
| Fast | 180 ms | Menu, tooltip |
| Standard | 240 ms | Drawer, tab |
| Deliberate | 360 ms | Chart change, scenario switch |
| Cinematic | 720 ms | Home page only |

Animate only transform and opacity. No counting-up numbers for emissions. No looping motion in the workspace. With reduced motion set, transitions become immediate and the globe is a still image.

### Language
Persist the choice, render it on the server, and set `lang` on the page. Today, Bangla coverage ranges from 96% (solutions, pilot) to 0% (sector pages, company pages, technology). The first routes to finish are the workspace and the farmer pages, where English-only text excludes the intended reader. Units, dates and digits follow one written rule, and a fluent reviewer signs off climate terms.

## 5. Signature screens

**Home.** Keep the globe. Reduce to seven sections: promise, bill-to-ledger demonstration, evidence trail, sectors, status of each capability, Bangladesh context, contact. The globe loads after the text and never blocks it.

**Command center.** The first screen answers four questions without scrolling: What are our emissions? How complete is the data? What needs attention? What changed? One banner at most, where there are four today.

**Decarbonisation Studio.** Three panes: measures on the left, forecast and target in the centre, assumptions and evidence on the right. Moving a budget slider updates the plan, with low, central and high cases always visible. The label "Planning scenario. Not a reported result." stays on screen and in exports.

**Climate Atlas.** The map fills the canvas. Selecting a site opens one drawer with imagery date, method, range and limits. Replace the eight large "Not available" cards with one status line.

## 6. What to avoid

Green gradients on everything; oversized empty KPI cards; invented telemetry; pulsing "live" dots without a live feed; tabs inside tabs; AI pictures presented as evidence; small uppercase labels above every heading; precision the data does not support, such as 1,420,950.

## 7. Visual acceptance criteria

A screen passes when all of these hold:

1. No content text is below 12 px, and no more than eight font sizes are used.
2. axe reports no WCAG 2.2 A or AA violation in both themes and both languages.
3. Every action works by keyboard, focus is visible, and focus returns after a dialog closes.
4. There is no horizontal overflow at 320, 390, 768, 1440, 1920 or 2560 px, or at 200% zoom.
5. Every figure shows unit, period and data class.
6. The page has at most one banner, one primary action per region, and 12 cards.
7. All text exists in English and Bangla, and the choice survives a reload.
8. LCP is 2.5 s or less on the mobile profile, CLS is 0.1 or less, and no console errors appear.
9. Loading, empty, error, offline and no-permission states are designed and tested.
10. Screenshots at the six widths are approved by a reviewer who did not build the screen.
