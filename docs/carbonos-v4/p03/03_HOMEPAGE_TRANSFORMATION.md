# 03. Homepage

## The story

| Chapter | What the visitor sees | Where the facts come from |
|---|---|---|
| Opening | One sentence on what CarbonOS does, two buttons, the globe | — |
| 1. The challenge | Each problem with its answer beside it, without statistics | Figures about exports and climate targets are on `/bangladesh-pilot`, each with a link to its source |
| 2. The proposition | Bill → value → approval → factor → report | The steps of the real workspace |
| 3. One bill, followed | A sample electricity bill in Bangla becomes a ledger line. The visitor clicks through the stages | The synthetic bill of the demonstration, labelled |
| 4. Where it applies | Industry and land use on one map, each with a link to its details and state | [Solutions](../../../src/content/marketing) and the capability list |
| 5. The product | Pictures of the real workspace, in the language and theme of the visitor | Taken by a script from the running product; file, date and commit are in the [list](evidence/tour-capture-manifest.json) |
| 6. What works today | Every capability with its status, in words | [capabilities.json](../../../inference/capabilities.json), the same list the service uses |
| 7. The pilot | What is proposed for Bangladesh, and that nobody has approved or funded it | [Pilot page](../../../src/content/marketing/publicPages.js) |

There are no customers, savings, partners or approvals on the page, because there are none to show.

## Measured

| | Before | After |
|---|---|---|
| Height at 1440 px | 11,055 px | 6,793 px |
| Height at 390 px | 18,900 px | See [12](12_CROSS_BROWSER_VISUAL_QA.md) |
| Three-dimensional scene | None | None. The globe is a drawing of real coastlines (Natural Earth) and works without scripts |

The headline is text in the first answer of the server. The globe is an image that loads beside it and never blocks it. It stands still for visitors who ask for less motion.

## Decisions

- **Product pictures instead of a live embedded workspace.** An embedded one would double the scripts of the page. The pictures are 120 files, of which a visitor downloads one per view.
- **The status list stays long.** It shows what is experimental or planned next to what works. Hiding that would make a better-looking page and a less honest one.
- **Font sizes.** The page uses 10 to 11 sizes; the target of eight holds inside the workspace. The headline and the sample bill need their own.

Solutions, Pilot, Technology, Trust and the sector pages use the same type, corners and buttons. Solutions shows each audience, what works for it now and what does not.
