# 13. The demonstration

The walk of P03 is unchanged and needs nothing from P04 ([script](../p03/13_EXECUTIVE_DEMO_EXPERIENCE.md)). P04 adds an **optional extra part** of about two minutes. Leave it out if time is short.

## The extra part

| # | Step | Say |
|---|---|---|
| 1 | Evidence vault, upload: the scan of a fictional Bangla bill (the file comes from the sample link on the page) | "This is a drawn bill of a fictional company. The reading happens now, on this laptop." |
| 2 | Wait about four seconds. 158,400 kWh appears, marked as unsure (with other versions of Tesseract it may be missing; then type it) | "The two readings disagreed, so the system asks a person." |
| 3 | The amount could not be read. Type 1,900,800 BDT from the picture | "It does not guess." |
| 4 | Try to approve it as the same person: refused. Change to Reviewer and approve | "Nobody approves their own work." |
| 5 | The total has not changed | "A document is not yet an entry in the accounts. That needs its own approval." |
| 6 | Copilot: ask about this bill. The answer opens the page | "Every statement leads to its source." |
| 7 | Ask about a CBAM exemption: refused | "If the sources do not say it, it says so." |

**Do not say:** 97 % accurate, tested on real bills, scanned for viruses, answered by a language model, legally compliant.

**If somebody asks how accurate it is:** "On real bills we do not know yet. We need 200 of them, with consent. That is part of the pilot."

## Nothing is prepared

The scan is read by the same service as any upload. There is no stored answer and no imitated waiting. If the reader is stopped, the page says that the document is still waiting.

## Rehearsals

Laptop, every network connection blocked by the system, commit `2a96e52`:

| Part | Language, theme | Result | Time of one run |
|---|---|---|---|
| Main walk | English, dark | **5 of 5** | 10.8–13.8 s |
| Main walk | Bangla, light | **5 of 5** | 9.2–12.0 s |
| Extra part | English, dark | **3 of 3** | 14.1–17.4 s |
| Extra part | Bangla, light | **3 of 3** | 16.8–20.3 s |

Records: [evidence/demo](evidence/demo/). The times are those of a script, not of a talk. The laptop was busy with other programs. Repeated once each on `5ed00b0` when it was quieter, the main walk took 7.4 and 7.8 s, as in P03, and the extra part 12.7 and 11.6 s. All passed.

In CI the rehearsal failed at first in WebKit, the engine of Safari. When a page is left, WebKit reports each cancelled request as an error, and the script took that for an error of the page. It now ignores this one message, and only while a page is being left. Ten of ten WebKit runs on the laptop then passed.

A wrong total, an error in the console or a request to an address outside the laptop makes a run fail. The totals are the same as in P02 and P03: 3,773.328 / 4,208.032 / 4,308.840 t.

**A person has not rehearsed yet**, neither the main walk nor the extra part. That condition of P03 stays open.

## Before the meeting

1. With a network, the day before: `scripts/demo/offline.sh build`. Tesseract with Bangla must be installed (`tesseract --list-langs` shows `ben`).
2. In the room: `scripts/demo/offline.sh`.
3. `DEMO_API=http://127.0.0.1:8100 node scripts/demo/rehearse.mjs --no-network`, and with `--documents` for the extra part. Both must say PASS.
4. "Reset demo data" before the audience comes.

If the extra part fails, skip it. The recordings of P03 cover the main walk only.
