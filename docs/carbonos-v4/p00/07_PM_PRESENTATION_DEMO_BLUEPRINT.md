# 07. High-level presentation and demo blueprint

## 1. Position

**CarbonOS should not be presented at this level today.** The live backend does not respond, the demo tenant holds one approved record, and some public pages claim credits and approvals that do not exist.

After P01, it is ready for a focused 7-minute demonstration of steps 1 to 5 and 9 to 10. The full story, including the decarbonisation scenario in step 7, needs P06.

**The message to land:** *Bangladesh can measure its industrial emissions in a way that auditors, buyers and lenders can check. We have built the record-keeping foundation, and we are asking for a pilot.*

## 2. The ten steps

| Step | On screen | Say | Data status | Ready after |
|---|---|---|---|---|
| 1. The challenge (60 s) | One slide-style page with three sourced facts | "Our exporters sell to markets that now ask for carbon data. Most factories hold that data on paper bills." | Public sources | P01 |
| 2. Why CarbonOS (45 s) | Bill → record → approval → report | "Every number can be traced to the bill it came from." | None needed | P01 |
| 3. Enter the demo (20 s) | One button, labelled demonstration workspace | "This is a fictional factory. The data is invented; the calculation is real." | Illustrative | P01 |
| 4. The factory (60 s) | Facility, ownership, footprint, data completeness | "The system shows what is missing as clearly as what is known." | Illustrative | P01 |
| 5. Bill to result (120 s) | Bangla electricity bill, highlighted value, approval by a second person, updated total | "One person enters, another approves. Nobody can approve their own figure." | Illustrative input, real calculation | P01 |
| 6. Ask a question (45 s) | A Bangla question with a cited answer, then one the system declines | "When the evidence is weak, it says so." | Official documents | P04 |
| 7. Reduction plan (90 s) | Budget slider, chosen measures, range to 2035 | "These are planning scenarios with stated assumptions, not promised savings." | Illustrative, stated assumptions | P06 |
| 8. From the sky (30 s) | Dated satellite image of a public location | "Satellites help us monitor land. This is not a credit calculation." | Real imagery, saved copy | P08; skip before then |
| 9. Project evidence (30 s) | Project file with "Awaiting independent verifier" | "Only an accredited verifier and a registry can issue credits. We prepare the evidence." | Illustrative | P01, wording only; full in P10 |
| 10. National opportunity (60 s) | Deployment diagram and the pilot request | "This could support national reporting, if government chooses." | Proposal | P01 |

The full version runs about 9½ minutes and leaves time for questions in a 15-minute slot.

## 3. Facts for step 1

Use no more than three, with the source on screen.

- Garment exports reached [$38.70bn in FY26, with 49.25% going to the EU](https://thefinancialexpress.com.bd/home/eu-share-erodes-as-bangladesh-rmg-exports-slip-164pc-to-3870b-in-fy26).
- Bangladesh's third climate plan targets a [20.31% cut below business as usual by 2035](https://unfccc.int/sites/default/files/2025-09/Bangladesh%20Third%20Nationally%20Determined%20Contribution%20(NDC%203.0).pdf): 6.39% unconditional and 13.92% dependent on support.
- Cabinet considered a [national carbon market framework on 7 December 2026](https://www.thedailystar.net/news/environment/news/bangladesh-wants-turn-emission-cuts-cash-heres-how-4360886). Reports differ on whether approval was final, so check its status in the week of the presentation.

Do not say that CBAM applies to garments. It does not.

## 4. Demo dataset: "Shapla Textiles (fictional)"

Stored in the repository as a versioned fixture, with a checksum shown on the demo's About panel.

| Item | Content |
|---|---|
| Organisation | One fictional group with a spinning mill and a dyeing unit |
| Period | 24 closed months and one open month |
| Records | Electricity, gas, diesel, refrigerant, rooftop solar; about 120 approved, 2 awaiting approval, 1 rejected, 1 missing month |
| Documents | 6 synthetic bills, 3 in Bangla, watermarked "Demonstration" and with no real utility logo |
| Factors | IPCC fuel factors with citations; grid factor labelled "Demonstration value. Not official." |
| Scope 3 | Categories 1, 3 and 4 with stated sources |
| People | Contributor, reviewer, administrator, auditor |
| Expected totals | Calculated once by an independent spreadsheet, stored with the fixture, and checked in CI |

The expected totals come from the independent calculation, not copied from the application's own output.

## 5. Reliability plan

```mermaid
flowchart LR
  A[Plan A<br/>Hosted, always on] -->|2 failed checks| B[Plan B<br/>Same app on the presenter laptop]
  B -->|laptop fails| C[Plan C<br/>Recorded walkthrough on second device]
```

- **Plan A.** Standalone ESG service on an instance that does not sleep. Started and checked 60 minutes before.
- **Plan B.** The same version, fixture and database file on the laptop, with no internet. We measured the ESG service starting in 0.8–1.1 seconds using 115 MB on our test Mac. It shows "Running offline on this device" at all times.
- **Plan C.** A captioned recording, labelled with its date and version.

Rules:
- Plan B runs the real calculation service. It replaces the browser-only offline handler, whose arithmetic is wrong.
- The app never switches plan by itself. The presenter chooses, and the label shows which one is running.
- Reset restores the fixture in under 10 seconds.
- No third-party call is needed for steps 1–5, 9 and 10. Fonts, map tiles and documents are bundled.
- The copilot in step 6 answers from local documents. A prepared answer is allowed only if labelled "Saved answer".
- No secret, token, console or email address appears on screen. Use a clean browser profile with notifications off.
- Each screen waits no more than 2 seconds, then shows a plain message instead of a spinner.

## 6. Questions to expect

| Question | Honest answer |
|---|---|
| Is this certified? | No. The methods follow the GHG Protocol. Independent verification is a planned step |
| Is government already using it? | No. We are proposing a pilot |
| Can it issue carbon credits? | No. An accredited verifier and a registry do that. We prepare the evidence |
| Which grid factor do you use? | The demonstration uses a placeholder. We found no official published grid average and would welcome one from DoE or the Power Division |
| Where is the data stored? | The demo holds only fictional data. For a pilot, hosting location is a decision to make together, and in-country hosting is possible by design |
| How is this different from foreign software? | It starts from Bangladeshi bills, works in Bangla and English, and shows evidence for each number |
| What do you need? | Three to five factories, access to real bills, an approved grid factor, and a named counterpart |

## 7. Words to use and avoid

| Use | Avoid |
|---|---|
| Prototype, demonstration, designed for | Certified, approved, official, sovereign |
| Planning scenario | Savings achieved |
| Verifier-ready evidence | Verified credits |
| Could support national reporting | National platform |
| Estimate with a stated range | Accurate, precise, tamper-proof |

## 8. Go or no-go, 24 hours before

All must be yes. Otherwise present with Plan B or postpone.

- [ ] Ten consecutive full rehearsals without an error, five of them offline
- [ ] Totals match the independent expected values
- [ ] Banned-claims check passes on every page that can be opened
- [ ] Every illustrative screen shows its label from the back of the room
- [ ] Bangla reviewed by a fluent speaker
- [ ] Plans B and C tested on the actual projector
- [ ] Facts and policy status rechecked that week
- [ ] A person who has not seen the product can repeat the message after watching

## 9. Presenter roles

One speaks, one drives, and one watches the health check and calls the switch to Plan B. Nobody edits data live except in step 5.
