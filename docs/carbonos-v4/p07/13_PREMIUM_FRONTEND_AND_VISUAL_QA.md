# 13. The Compliance Command Center

`/platform/esg?section=compliance`, marked **Experimental**. Components, colours and type of P03. No new package.

## Views

| Group | Views |
|---|---|
| Readiness | Overview, What applies, Requirements, Evidence, Missing information |
| Suppliers | Supplier network, Requests, Supplier data and Scope 3 |
| Products | CBAM data, Product footprint |
| Packages and sources | Packages, Sources, History |
| Disclosures and boundaries | The two views that were there before, unchanged |

View, period, framework and request are in the address, so a colleague can be sent to the same place.

## Design decisions

- **What is open comes first**, sorted by who can help. No gauge and no percentage.
- A state is a sign **and** a word, never only a colour.
- Each requirement says whom it binds and whether it is a law, a standard, a contract or a request.
- Buyer and supplier see the same request, each from its own side.
- Refusals name the field that is missing and stand beside it.
- The browser loads one framework at a time, not all texts.
- No figure is calculated in the browser.

## States

| State | Page |
|---|---|
| Loading | Frame with a sentence; layout shift 0 |
| No period, no supplier, no package | What to do first |
| No permission | The control is absent or the reason is stated |
| Confidential | "The supplier marked this answer as confidential" |
| No connection | Message with "Try again" |
| Somebody else saved in the meantime | Asks to load the newer version; the one already saved is not overwritten |

## Tests

[p07-compliance.spec.ts](../../../tests/e2e/p07-compliance.spec.ts): nine tests, among them the whole exchange with two organizations, refusals, Bangla, dark, a change of language, keyboard and axe without a finding.

| Screen | Laptop, Chromium |
|---|---|
| Desktop 1440 | 9 of 9 |
| Tablet 1024 | 9 of 9 |
| Phone | 8 of 8; the keyboard test is skipped on phones |

Firefox, WebKit and the complete suite: [18](18_FULL_REGRESSION_AND_CI.md).

## What the visual check changed

| Seen | Repaired |
|---|---|
| Table and panel had the same name for screen readers | Own names |
| Figures per tonne lost decimals | Six significant digits |
| "in effect from … to —" | "to now" |
| Fields for clinker, nitrogen or route on every good | Only where the CN code needs them |
| Two forms side by side were too narrow | One below the other |
| Bangla digits and a word outside the glossary in texts of the service | As everywhere else |
| History without words for the new steps on another page | Words moved to the shared texts |

## What CI found

After a change of language on this page, other parts of the workspace showed keys such as `nav.openMore` instead of words. The page had added its error texts to the shared texts of both languages, and the library then took the second language for loaded. The texts are now in the shared files. A new browser test and a new JavaScript test cover it.

## Pictures

| | English, light, 1440 | Bangla, dark, 1440 | Bangla, light, 390 |
|---|---|---|---|
| Overview | [picture](evidence/screens/overview-en-light-1440.png) | [picture](evidence/screens/overview-bn-dark-1440.png) | [picture](evidence/screens/overview-bn-light-390.png) |
| Requirements | [picture](evidence/screens/requirements-en-light-1440.png) | [picture](evidence/screens/requirements-bn-dark-1440.png) | [picture](evidence/screens/requirements-bn-light-390.png) |
| Network | [picture](evidence/screens/network-en-light-1440.png) | [picture](evidence/screens/network-bn-dark-1440.png) | [picture](evidence/screens/network-bn-light-390.png) |
| CBAM | [picture](evidence/screens/cbam-en-light-1440.png) | [picture](evidence/screens/cbam-bn-dark-1440.png) | [picture](evidence/screens/cbam-bn-light-390.png) |
| Sources | [picture](evidence/screens/sources-en-light-1440.png) | [picture](evidence/screens/sources-bn-dark-1440.png) | – |
| Packages | [picture](evidence/screens/packages-en-light-1440.png) | – | [picture](evidence/screens/packages-bn-light-390.png) |
| Others | [applies](evidence/screens/applicability-en-light-1440.png), [missing](evidence/screens/worklist-en-light-1440.png), [Scope 3](evidence/screens/scope3-en-light-1440.png), [footprint](evidence/screens/footprint-en-light-1440.png) | | |

No view is wider than the screen.

**All visual review was done by the same agent that wrote the page.** NOT EVALUATED: a fluent reader of the Bangla texts, a real screen reader, iPhone, Android phone, projector.
