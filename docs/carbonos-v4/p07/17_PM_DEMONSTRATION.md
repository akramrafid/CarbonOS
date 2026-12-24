# 17. The demonstration

The walk of P03 (seven minutes) is unchanged and needs nothing from P07 ([script](../p03/13_EXECUTIVE_DEMO_EXPERIENCE.md)). P07 adds an **optional part of about five minutes**. Leave it out if time is short.

**The company, its supplier, the documents and all figures are invented.** The page says so. Say it too, before the first figure.

## The extra part

Open "Compliance Command Center" as Contributor.

| # | Step | On screen | Say |
|---|---|---|---|
| 1 | Overview | 36 points can be prepared now, 4 need a qualified person | "This is a list of work, not a grade." |
| 2 | Open GRI 102 and 103 | Applies to a report published in March 2027. GRI 305 shows "Replaced for these dates" | "The software knows which version counts on which day." |
| 3 | The requirements | 6 partly supported, 8 missing, 1 calculation not possible | "Nothing is supported yet. It says so." |
| 4 | Open GRI 102-7, Scope 3 | What is there, what is missing, where the text is | "The missing piece is with a supplier." |
| 5 | Suppliers: new request | Dyes and auxiliaries, kilograms, period, boundary | "We ask for exactly this, nothing else." |
| 6 | Change to **Supplier** | Another organization, its own documents. Share one, send the answer | "The supplier decides which document we see." |
| 7 | Change to **Reviewer** | Remarks: "claim not verified". Accept | "Accepted means: usable. It does not mean: verified." |
| 8 | Contributor: take over as draft, complete the entry. Reviewer: review it | One missing piece less at 102-7 | "Two people, always." |
| 9 | Packages: save | Draft with open points | "The open points stand on the first page. Nobody can remove them." |
| 10 | The document | Notice, limitations | "This is not sent to anybody. A person, and for some points a qualified one, has to finish it." |

Reset the demo data before the next audience.

**Do not say:** compliant, certified, GRI-approved, submitted, verified supplier, Higg score, ready for CBAM, legal advice.

**If somebody asks "Are we compliant then?":** "The software cannot say that. It shows what is there and what is missing. Compliance is decided by a person who is responsible for it, in some cases by an authority or a verifier."

**If somebody asks about CBAM:** "Clothing is not covered. For steel or cement we prepare data for the importer in the EU. The importer declares."

**If somebody asks about the Bangladesh Bank guideline:** "It binds banks. Your bank may ask you for data because of it. Then its question is what counts."

**If somebody asks about Higg:** "We have no connection to Worldly and no score. We help to collect the evidence."

## Nothing is prepared

Request, answer, checks, decision, drafts and package are made by the service while the audience watches. The supplier is a real second organization in the database, made for this one visitor and removed with the workspace.

## Rehearsals

On the laptop, commit `fceea96`, every request of the browser to an outside address refused:

| Part | Language, theme | Result | Time of one run |
|---|---|---|---|
| Compliance | English, light | **5 of 5** | 9.2–10.5 s |
| Compliance | Bangla, dark | **5 of 5** | 10.4–10.7 s |
| Main walk | English, dark | **1 of 1** | 11.2 s |
| Main walk | Bangla, light | **1 of 1** | 10.3 s |

Records: [evidence/demo](evidence/demo/). In CI the part runs without a network ([18](18_FULL_REGRESSION_AND_CI.md)). The times are those of a script, not of a talk.

After these rehearsals the entry for GRI 305-6 and 305-7 was added. That changed the first figure from 34 to 36.

**A person has not rehearsed yet.** That condition of P03 stays open.

## Before the meeting

1. The day before: `scripts/demo/offline.sh build`.
2. In the room: `scripts/demo/offline.sh`.
3. `node scripts/demo/rehearse.mjs --no-network`, and with `--compliance` for this part. Both must say PASS.
4. "Reset demo data".

If the extra part fails, skip it.
