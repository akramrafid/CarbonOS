# 15. The pages of Industrial Monitoring

A new section of the workspace, English and Bangla, light and dark, from phone to desktop.

![The facility, a week](evidence/screens/site-en-light-1440.png)

| Picture | English | Bangla |
|---|---|---|
| Facility | [light](evidence/screens/site-en-light-1440.png) | [dark](evidence/screens/site-bn-dark-1440.png), [phone](evidence/screens/site-bn-light-390.png) |
| One meter | [light](evidence/screens/meter-en-light-1440.png), [four weeks, dark](evidence/screens/month-en-dark-1440.png) | [dark](evidence/screens/meter-bn-dark-1440.png), [phone](evidence/screens/meter-bn-light-390.png) |
| Readings as sent | [light](evidence/screens/readings-en-light-1440.png) | |
| Devices | [light](evidence/screens/devices-en-light-1440.png) | [phone, dark](evidence/screens/devices-bn-dark-390.png) |
| Incidents | [light](evidence/screens/incidents-en-light-1440.png) | [phone](evidence/screens/incidents-bn-light-390.png) |
| One incident | [light](evidence/screens/incident-en-light-1440.png) | |
| Comparisons | [light](evidence/screens/compare-en-light-1440.png) | [phone](evidence/screens/compare-bn-light-390.png) |
| Before any meter exists | [light](evidence/screens/empty.png) | |

All pictures are of the running program with the simulated factory.

## From the facility to the single reading

| Step | What a person sees |
|---|---|
| Facility | Counted, highest quarter-hour, meters heard, open incidents |
| Where it went | A band from the main meter to each meter behind it, as wide as its amount. The rest is a part of its own |
| All meters at one instant | One slider reads every curve at the same time |
| One meter | Curve, the same as a table, map of the hours, quality, findings, how it is set up, waiting decisions |
| One day | A click on a finding or on a day of the map |
| The readings | The digits as they were sent, their message, and what became of each |
| Incident | What was seen, the readings around it, who did what, the next step |

Site, meter and dates stand in the address, so that a view can be sent to a colleague.

## States that can always be told apart

| State | How it looks |
|---|---|
| Simulated | A frame with dashes and the word, on every page and beside every simulated meter |
| Heard recently, silent, never heard, not set up, not in service | Sign and word, never colour alone |
| Time not measured | Hatched, with "not measured" when it is read. Never a line, never zero |
| Partly covered | "Covers 97 % of the period. The rest is not filled in." |
| Reading not used | Marked in the curve and named in the list |
| Service does not answer | A message and "Try again". No old figure stays |
| Experimental rule | The word stands beside it |

The page says when it last asked the service. It never says "live".

## Access

| Check | Result |
|---|---|
| Automatic check (axe, WCAG 2.2 AA) on all five views, the forms and drawers | No finding, in both languages and themes. The first run found two regions with the same name on three views; corrected |
| Keyboard | Every curve is a slider: arrows, Page Up and Down, Home and End. The value is spoken as a sentence |
| Figures as a table | Each curve |
| Phone, 390 px | No sideways scrolling |
| Contrast | 74 pairs of colours, all at least 4.5 : 1 |
| First content and shift of the page | [16](16_PERFORMANCE.md) |
| Browsers | Chromium in three sizes; Firefox and WebKit: [21](21_REGRESSION_AND_CI.md) |
| Fluent reader of Bangla, real screen reader, real phones, a person from a factory | **NOT EVALUATED** |

The design was judged by its author only.

## Left out

- A picture of the factory floor and moving animations: they would show something that nobody measured.
- A state of a machine as a curve. Its durations are in the answer of the service.
- A comparison of two factories and energy for each piece ([12](12_ENERGY_ANALYTICS.md)).
- A button for a ledger draft ([13](13_ACCOUNTING_INTEGRATION.md)).
