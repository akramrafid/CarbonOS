# 13. The demonstration for the meeting

About seven minutes, on the presenter's own laptop, without internet.

## The walk

Open the workspace and choose **Present**. A bar at the bottom shows the step and one sentence for the audience. Page Down, Page Up and a presenter's remote control move it.

| # | Step | On screen | Say |
|---|---|---|---|
| 1 | What CarbonOS is | Homepage | "Records of industrial emissions that others can check, from the bill to the report." |
| 2 | The challenge | Pilot page with its sources | "Exporters are asked for emissions data. Every fact here links to its source." |
| 3 | A fictional factory group | Command Center | "One total, how sure it is, what waits for a person, which months have no record." |
| 4 | A bill becomes a record | Sample bill in Bangla | "It reads the values and shows where each one stands. A person confirms them." |
| 5 | A second person decides | Ledger, waiting records | "Nobody can approve what they entered." Change to Reviewer and approve |
| 6 | A real calculation | Reporting period | "The service calculates from approved records. The browser calculates nothing." Press Calculate |
| 7 | What is known and what is not | Completeness | "Missing months are named and never counted as zero." |
| 8 | Back to the bill | Report, one figure, its evidence | "From the figure to the record, the people, the factor and the bill." |
| 9 | The pilot | Proposal | "This is a proposal. Nobody has approved or funded it." |

**The message:** Bangladesh can measure its industrial emissions in a way that auditors, buyers and lenders can check. The foundation is built, and we ask for a pilot.

**Do not say:** certified, approved, official, sovereign, verified credits, tamper-proof. Do not say that CBAM applies to garments.

## What the mode hides, and what it never hides

It hides the menus and the tools of the header. It keeps on every step: "Fictional company, real calculation. Not assured.", the demonstration notice inside the workspace, the labels of synthetic data and the ranges. Reload, language change and links keep the step.

Every total comes from the same service and calculation as in normal use. The expected totals were calculated by a separate program, and the rehearsal compares them.

## Before the meeting

1. The day before, with a network: `scripts/demo/offline.sh build`.
2. In the room: `scripts/demo/offline.sh`, then open the address it prints.
3. `DEMO_API=http://127.0.0.1:8100 node scripts/demo/rehearse.mjs --no-network` must say PASS.
4. "Reset demo data" puts the workspace back to its starting state.

If the laptop fails, play one of the two new recordings, English and Bangla, 43 seconds each ([plan C](../p01/07_OFFLINE_AND_HOSTED_DEMO_ARCHITECTURE.md)). They are on the laptop in `.demo-offline/recordings/`, named after commit `4d9dd7c`, and are not in the repository. **Copy them to a USB stick as well.** Version, data status and date stand on every frame. `rehearse.mjs --video` makes a new one.

## Rehearsals

| Where | Language, theme | Runs | Result | Time of one run |
|---|---|---|---|---|
| Laptop, every network connection blocked by the system | English, dark | 5 | **5 of 5** | 7.0–7.7 s |
| The same | Bangla, light | 5 | **5 of 5** | 7.3–7.8 s |
| CI without a network: Chromium, Firefox, WebKit | Both | 5 in each browser | **15 of 15** | 11.4–18.5 s |

All on commit `85f29c1`. Records: [English](evidence/demo/rehearsal-offline-en.json), [Bangla](evidence/demo/rehearsal-offline-bn.json).

Each run starts with a clean browser and does the whole path: home, pilot page, workspace, sample bill, checking values, sending, a refused approval of one's own record, approval by a second person, calculation, report, evidence, project file, proposal, reset. A wrong total, an error in the console or a request to an address outside the laptop makes it fail. The times are those of a script and not of a talk.

The nine steps of the presentation mode have their own test in both languages: `p03-presentation.spec.ts`.

**A person has not rehearsed yet.** The real projector, the talk and questions from the audience need one.
