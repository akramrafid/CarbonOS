# 14. The demonstration

The walk of P03 (seven minutes) is unchanged and needs nothing from P06 ([script](../p03/13_EXECUTIVE_DEMO_EXPERIENCE.md)). P06 adds an **optional part of about four minutes**. Leave it out if time is short.

**The company, the costs and the savings are invented.** The page says so in two labels. Say it too, before the first figure.

## The extra part

Open "Decarbonization Studio" as Contributor.

| # | Step | On screen | Say |
|---|---|---|---|
| 1 | The company and its base year | Shapla Textiles (fictional), 2024–25, locked, 8,268.0 tCO₂e | "This figure comes from approved bills. Nothing we do here can change it." |
| 2 | The catalogue, "Add a measure" | 23 measures with source and limits | "It explains how each one works. It contains no prices. Prices have to come from suppliers." |
| 3 | Untick LED lighting, tick it again | The plan changes at once, one sentence says how | "The service works it out again each time." |
| 4 | Budget: 60 million | 12 of 19 measures, 59.95 million, −15.4 % by 2030 | "The best choice among all combinations, for these invented costs." |
| 5 | Move the budget to 90 million | 9 measures, 89.55 million, −20.1 % | "Fewer measures, more effect. Now the solar roof fits in, and four smaller ones go out. A list from cheap to expensive would not show this." |
| 6 | Back to 60, "Cost curve" | Alone and together: 11,861 and 11,589 t | "Savings overlap. We count the overlap once." |
| 7 | "Year by year" | 2030: 6,995 t. Above it: target −25 % not reached, 128 million needed (rounded from 127.5) | "It says openly that the target is not reached." |
| 8 | Discount rate from 8 to 12 % | Present value from 41.8 to 23.9 million | "One assumption, another result. That is why every assumption has a source." |
| 9 | "What if" | All unfavourable: −50.3 million | "If everything goes wrong, it loses money. You should know that before you invest." |
| 10 | "Versions", save, open the document | Plan for measurement | "A pilot would measure 12 months before and 12 months after. Only then may somebody speak of a saving." |

Put the discount rate back to 8 %, or reset the demo data, before the next audience.

**Do not say:** guaranteed savings, verified reduction, carbon credits, return on investment for your factory, approved by a ministry, supplier offers, science-based target, artificial intelligence.

**If somebody asks what it would cost for a real factory:** "We do not know. It needs a survey and offers. That is the first step of a pilot."

**If somebody asks whether it is the best plan:** "The best one among the measures entered, under these assumptions. A second program tried the combinations and found the same."

**If somebody asks about 2030:** "This is no forecast. It repeats the base year and changes what the measures change."

## Nothing is prepared

Every figure is worked out by the same service as for a real organization when the page asks for it. There is no stored result and no imitated waiting. An organization of its own starts with an empty plan, without any price.

## Rehearsals

On the laptop, commit `1fe1df5` (product as in `fc82b18`). Every request of the browser to an outside address was refused:

| Part | Language, theme | Result | Time of one run |
|---|---|---|---|
| Studio | English, light | **5 of 5** | 9.5–10.6 s |
| Studio | Bangla, dark | **5 of 5** | 8.9–10.3 s |
| Main walk | English, dark | **2 of 2** | 8.2–8.8 s |
| Main walk | Bangla, light | **2 of 2** | 7.7 s |

Records of this series: [evidence/demo](evidence/demo/). The same 14 runs had passed on `d19d006`. An earlier state of the same day ran once in each language with **every** network connection blocked by the system, the service included: passed (17.7 s and 12.7 s). In CI the part runs without a network in Chromium, Firefox and WebKit ([16](16_FULL_REGRESSION_AND_CI.md)).

A wrong figure for either budget, a missing label, an error in the console or a request to an outside address makes a run fail. The times are those of a script, not of a talk.

**A person has not rehearsed yet.** That condition of P03 stays open.

## Before the meeting

1. The day before: `scripts/demo/offline.sh build`.
2. In the room: `scripts/demo/offline.sh`. Ready after about 2 s.
3. `node scripts/demo/rehearse.mjs --no-network`, and with `--studio` for this part. Both must say PASS.
4. "Reset demo data" before the audience comes.

If the extra part fails, skip it.
