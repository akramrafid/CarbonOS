# 11. Accessibility

Target: WCAG 2.2 AA. **Checked by automated tests and with the keyboard in a real browser. No screen reader and no person with a disability has tested the pages.** Automated tools find only a part of all faults, so this is not a statement of conformity.

## What is tested on every run

| Check | Where | How |
|---|---|---|
| axe with the WCAG 2.0, 2.1 and 2.2 rules, A and AA | All 38 addresses in the list, two languages, two themes, three screen sizes | `all-routes.spec.ts`: any violation fails |
| `lang` in the server's answer and after loading | The same | same |
| Page fits at 320 px (equal to 400 % zoom of 1,280) and at 720 px (200 % zoom of 1,440) | The same | "every route fits every width" |
| Text and background | 74 pairs, dark and light | `check_contrast.mjs`, limit 4.5:1 |
| One main heading, one primary button | Main pages | `page-hierarchy.spec.ts` |
| Whole demonstration by keyboard alone | Two languages | `demo-keyboard.spec.ts` |
| Focus goes into a dialog, stays there and returns | Dialogs, menus, search | `phase03-workspace.spec.ts`, `demo-keyboard.spec.ts` |
| Names and messages in both languages | Every text key | `uiTexts.test.mjs` |

## How the difficult parts work

| Part | Without a mouse | Without colour | Read aloud |
|---|---|---|---|
| Tables | Arrow keys between rows, Enter opens the details | States have a shape and a word | Real table with a caption; it stays one on a phone, where it looks like blocks |
| Charts | Nothing to operate | Scope 1, 2, 3 in words, every value printed | The chart is the table |
| Map | Arrow keys move, + and − zoom, a button reads the middle of the map | Legend with values | A list of places beside the map; it does not depend on the map |
| Dialogs | The browser's own dialog | – | Named by its title |
| Errors in forms | Focus goes to the first field | Text, not only a red line | Announced by the browser, in the language of the page |
| Presentation | Page Down and Page Up; arrow keys stay with a field or table that has the focus | – | The sentence of each step is announced |

Motion: nothing repeats for ever, and with reduced motion switched on, pages change at once. Buttons on a phone are at least 44 px high. Small tabs are 32 px, above the 24 px that WCAG 2.2 AA requires.

## Not evaluated

| | Why |
|---|---|
| VoiceOver, NVDA, TalkBack | Need a person. Open since P01 (owner action 4) |
| Safari on a Mac, iPhone, Android phone | No devices. WebKit in Playwright is close to Safari but is not Safari |
| Voice control, switch control, high-contrast mode of Windows | No devices |
| How natural the Bangla names of buttons sound when read aloud | Needs a fluent listener |
