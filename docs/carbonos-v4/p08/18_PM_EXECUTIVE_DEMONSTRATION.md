# 18. The demonstration

The walk of P03 (seven minutes) is unchanged and needs nothing from P08 ([script](../p03/13_EXECUTIVE_DEMO_EXPERIENCE.md)). P08 adds an **optional part of about four minutes**. Leave it out if time is short.

**The company is invented. The satellite images are genuine.** Say both before the first image. The place is a public coast in the Sundarbans; no project, company, farmer or government body takes part.

## The extra part

Open "Earth Observatory" as Contributor.

| # | Step | On screen | Say |
|---|---|---|---|
| 1 | A genuine image | Katka coast, natural colours | "This is a real image of a public satellite." |
| 2 | "Where this image comes from", then "Check again" | 9 February 2026, number of the scene, licence, "the same" | "Stored for this demonstration, not loaded live. The software proves that nobody changed it." |
| 3 | The area | 1,648 ha | "Measured on the shape of the Earth, not counted in pixels." |
| 4 | "Two dates" | 2018 beside 2026, with a divider | "Eight years, the same season." |
| 5 | "What changed", then a second later image | 23 ha less green become 9 ha | "One image gives hints. A second one removes many of them. The cause is not visible." |
| 6 | "One date", July 2024, layer "Quality" | Clouds, "Too cloudy for figures" | "Where it saw nothing, it says nothing." |
| 7 | "Field records" | Missing evidence | "Nobody has measured here. The list says what is missing." |
| 8 | "Evidence" | 2 of 13 steps, NOT CREDITABLE | "Green is not carbon, and carbon is not a credit." |
| 9 | Make a summary, check it again | "The same result" | "Anybody can work it out again." |
| 10 | The remaining steps | Field plots, tested model, comparison, outside verification | "This is the work before a credit. The last two steps can never be done by this software." |

Reset the demo data before the next audience.

**Do not say:** captured carbon, tonnes, credits earned, certified, verified, approved by the Forest Department or government, live from space.

**If somebody asks "How much carbon is this?":** "Nobody can say that from an image. It needs measured trees in this place and a tested model."

**If somebody asks "Did somebody cut the forest?":** "The map shows places to look at. It can also be salt, storm, tide or haze."

**If somebody asks about income for farmers:** "There is none to show. First the evidence, then an outside check, then a registry decides."

## Without a network

The ten images are part of the software (9 MB). `scripts/demo/offline.sh` switches downloads off, and the map then has a plain background. A live search needs a network and is not part of the walk.

## Rehearsals

| Part | Language | Runs | Result | Time of the program |
|---|---|---|---|---|
| Earth Observatory, ten steps | English, light | 3 | [Passed](evidence/demo/observatory-en.json) | 9 to 16 s |
| Earth Observatory, ten steps | Bangla, dark | 2 | [Passed](evidence/demo/observatory-bn.json) | 9 to 16 s |
| Main walk with its expected totals | English and Bangla | 1 each | [Passed](evidence/demo/main-en.json), [passed](evidence/demo/main-bn.json) | 12 s |

Every request that would have left the computer was blocked, and none was tried. In CI the same walk runs in three browsers with the network of the whole machine switched off ([21](21_FULL_REGRESSION_AND_CI.md)). A program clicked, not a person. The four minutes are an estimate.

Two people should rehearse once with the real projector: **NOT EVALUATED**.
