# 08. Two languages, and the WebKit defect

## Part 1. The lost language (hand-over item C, P02 F-06)

**In P02**, one of 14 CI runs in WebKit found the page in English after a reload although Bangla had been chosen. The cause was not known, and the test passed on the second try.

### Cause

Changing the theme covered the page with a picture of its old state for 620 ms (`document.startViewTransition`). During that time a click reached the picture and not the button. Whoever switched to dark and then quickly to Bangla lost the second click. The reload was not involved: Bangla had never been chosen.

It was never a WebKit defect. WebKit on the desktop was only where the timing happened to meet it.

| Clicks lost out of 6, before the fix | Right after the theme change | 300 ms after |
|---|---|---|
| Chromium | 6 | 6 |
| WebKit | 0 | 6 |

Playwright's own click waits until nothing covers the button. That is why the test nearly always passed, and why a second pass proved nothing. The new tests click at a position on the screen, as a person does, and have **no second try**.

### Fix

| Change | Commit |
|---|---|
| The picture transition is gone. Colours fade for 200 ms while the page stays usable | `905458a` |
| The choice is written to cookie and storage in the same moment as the click | `905458a`, `878378f` |
| A page kept by the browser for Back and Forward, and other open tabs, take over the last choice | `905458a` |
| The browser tab gets its title in the new language at once | `eec309f` |

### A second defect, found while testing the first

On the Bangla homepage WebKit reported that the server's page and the browser's page differ (React error 418), and drew the page twice. The server wrote the number 11 as ১১, WebKit wrote it as 11. Numbers no longer depend on the language settings of a browser. All digits are Latin in both languages, and a test forbids the old way of writing them. 42 page loads each in WebKit and Chromium were then free of the error.

### A third defect, made and found in P03

Our first version translated the title of the browser tab by asking the server for the page again. A visitor who changed the language and followed a link right away came back to the old page. WebKit and Firefox cancel the open request when a visitor leaves, and Next.js answers a cancelled request by opening the old address.

| Way lost out of 6 | With the extra request | Now |
|---|---|---|
| WebKit | 6 | 0 |
| Chromium | 0 | 0 |

The title is set in the browser now and nothing is asked again (`eec309f`). Firefox showed the same cancelled requests in CI.

### Tests

[p03-language.spec.ts](../../../tests/e2e/p03-language.spec.ts), ten cases:

| Asked for in the P03 brief | Case |
|---|---|
| Switching, right after a theme change | Clicks 0, 40, 150, 300 and 500 ms after it |
| Rapid changes | Five clicks in a row; page, cookie and server agree |
| Navigation, Back and Forward | Both directions, after a change on another page |
| Reload, new tab, another open tab | Each covered |
| A link followed right after the change | Covered, with the title of the tab |
| `lang` from the server, no double drawing | Checked in the HTML and in the console on four pages |

RESULTS_WEBKIT

## Part 2. Bangla everywhere (hand-over item B)

The disclosure panel was in English in Bangla mode. It was not the only place. All sections, dialogs, form messages, empty states and errors are translated now.

| Subject | How it is solved |
|---|---|
| Texts of the service, such as a gap in a disclosure | The service sends a code beside its English sentence; the page has the words in both languages |
| Messages of the browser, such as "fill in this field" and "no file chosen" | Own texts in the language of the page, not that of the operating system |
| Refusals the service explains in its own words | Shown in English, introduced in Bangla: "Message of the service (in English): …" |
| Dates, ranges, units, singular and plural | One place, [format.js](../../../src/lib/format.js) |
| Font | Our own copy of Noto Sans Bengali, asked for early. A page keeps the letters it was first drawn with (`8088350`), see [10](10_PERFORMANCE_OPTIMIZATION.md) |
| Line height | Bangla letters are taller. Headlines get a line height of 1.35 in Bangla |
| Browser tab | A title for every page and section in both languages |
| Loading | A visitor downloads one language, and no Bangla font on an English page |

Tests: both languages have the same keys and the same placeholders. Every text that the code asks for exists. A missing text is an error in the console, and the test of every page fails on it. The same test reads each page in both languages and themes for accessibility faults.

The terms are in the [glossary](GLOSSARY_EN_BN.md). It also settled the words that had two translations, such as নিঃসরণ and সময়কাল.

### What stays English

Names and codes: GHG Protocol, Scope 1 to 3, units, factor families, fingerprints, names of files, the text of source documents, API documentation for developers and the names of the fictional facilities.

### Open: review by a person

**No fluent Bangla speaker has reviewed these texts.** They were written by the development team with an AI assistant. This is owner action 4 of P01, and it grew: P03 added or changed most of the texts. The glossary marks the words where an opinion matters most.
