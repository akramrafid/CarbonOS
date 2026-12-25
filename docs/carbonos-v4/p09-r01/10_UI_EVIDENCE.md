# 10. The pages, before and after

27 pictures of the pages before and 27 after, taken by the same program from running builds with the same invented factory: [before](evidence/screens/before/), [after](evidence/screens/after/), [program](evidence/screens.mjs). Each view in English and Bangla, on a desktop (1,440 px) and a phone (390 px), in the light design, and in the dark design on the desktop. Nothing in the pictures was changed.

| View | Before | After |
|---|---|---|
| **All views** | Changing the facility gave no hint where something was wrong | The list of facilities shows the number of open incidents; other facilities with incidents are named with a direct way there |
| **Facility** | A meter that fell silent looked the same as one with a fault | Each meter says whether an incident is open; a simulated meter says why it falls silent |
| **Meter** | No way to the meters before and behind it, or to its incidents | Both, each with one press |
| **Devices** | Alphabetical; a long notice stood first; maker and number repeated the name | "7 of 7 meters were heard recently" stands first, devices with trouble lead the list, open incidents stand beside the contact, the notice stands below |
| **Incidents** | In order of time. One had to close an incident to see the next. The line of time had no days | Most important first; previous and next inside the drawer, with the place in the list; days on the line of time; the list stands before it |
| **Comparison** | Figures only | A bar for each part; what nobody measured separately is hatched, as everywhere |
| **Phone** | People with single facilities would have seen tabs they may not open | Their own tabs: meters, evidence, settings |
| **New** | | Checks by a timer with their record; retention and archive; facilities of a member in "Team" |

The numbers in the second column are those of the demonstration at the time of the picture.

## Checked

| Check | Result |
|---|---|
| Automatic accessibility check, English and Bangla, both designs | See [12](12_REGRESSION_AND_CI.md) |
| Contrast of all 74 pairs of colours | At least 4.5 to 1 |
| Keyboard: tabs, drawer, previous and next, focus comes back | Browser tests |
| Width of 390 px: no sideways scrolling | Browser tests |
| Bangla: no missing text, Latin digits as decided in P03 | Test of both languages; **no fluent reader has checked the new sentences** |

## Not checked

A real screen reader, a real phone, a projector, and a person who works in a factory. All of them stay NOT EVALUATED.
