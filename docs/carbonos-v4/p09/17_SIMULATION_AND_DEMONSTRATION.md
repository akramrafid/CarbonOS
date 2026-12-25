# 17. Simulated factory and demonstration

## The factory that does not exist

Code: `inference/esg_rag/meter_simulator.py`, version `meter-simulator-1`.

| | |
|---|---|
| Meters | Main electricity meter, two sewing lines and compressed air behind it, boiler gas, power, temperature of the hall |
| Readings | One each 15 minutes for 28 days, 18,683 in 19 messages |
| Repeatable | The same seed gives the same digits. There is no random source |
| Way | Registered by the ordinary rules (two different people), sent through the ordinary entrance with an ordinary key that is revoked afterwards |
| Planted faults | Gap of five hours, constant temperature for ten hours, one impossible value, use at night on line B |
| Truth | What each meter "used" in each quarter-hour is known exactly, which no real meter can offer |

**What it proves:** the way from message to figure loses and invents nothing, and the rules find these four faults.
**What it does not prove:** anything about real meters, real faults, networks in a factory or the savings of a customer. The faults were planted by the same people who wrote the rules.

It is loaded once and does not continue to send. After an hour its gateway is reported silent, which is true. A stream of invented readings that looks like a running factory was left out on purpose.

It can be loaded only in a demonstration workspace, once, and disappears with "Reset demo data".

## Optional part of the demonstration

The seven-minute walk of P03 is unchanged ([script](../p03/13_EXECUTIVE_DEMO_EXPERIENCE.md)). This part takes about four minutes more. Leave it out if time is short.

**Say first: "This factory is invented. A program calculated the readings. No meter is connected."**

Open "Industrial Monitoring" as Contributor.

| # | Step | On screen | Say |
|---|---|---|---|
| 1 | The empty page | "No meter is registered for this facility" | "A meter counts only after two people approved it." |
| 2 | "Load the simulated factory" | Figures, "Simulated", where the electricity went | "What no meter measured separately is shown as its own part." |
| 3 | Move the slider | All seven meters at one instant; a hatched gap | "Nothing arrived here. The page says so and draws no line across." |
| 4 | "Sewing line A", then "See the day" at "Impossible value", then "See the readings" | 999999999.000, "Impossible, not used" | "The digits stay as they came. The total leaves them out." |
| 5 | "Incidents", check the last seven days | Three incidents | "Three things to look at. Not three defects." |
| 6 | "Use outside working hours" | The curve around it. No button to close it | "Who set the meter up cannot close this." |
| 7 | As Reviewer: a reason, "Expected", resolve | "Resolved", with the history | "A second person decided, and it stays written down." |
| 8 | "Comparisons" | Parts and rest; the rule for the ledger | "Simulated meters never enter the ledger. Bills stay the source." |

Reset the demo data before the next audience.

**Do not say:** live, connected, real-time, verified, predictive maintenance, savings found, works with your meters.

**If somebody asks "Which meters do you support?":** "None has been tested yet. The interface for gateways is written down. The first real one needs a pilot factory."

**If somebody asks "Does it warn us at night?":** "Not yet. It checks when somebody asks."

## Rehearsals

`node scripts/demo/rehearse.mjs --no-network --monitoring` walks these eight steps and the reset, and compares the shown amount with the answer of the service.

| Part | Language | Passed | Seconds | Record |
|---|---|---|---|---|
| Meters, eight steps | English, light | 3 of 3 | 11 to 16 | [monitoring-en](evidence/demo/monitoring-en.json) |
| Meters, eight steps | Bangla, dark | 2 of 2 | 10 | [monitoring-bn](evidence/demo/monitoring-bn.json) |
| Main walk of P03 | English, dark | 1 of 1 | 9 | [main-en](evidence/demo/main-en.json) |
| Main walk of P03 | Bangla, dark | 1 of 1 | 9 | [main-bn](evidence/demo/main-bn.json) |

No request left the computer. The first try of the part about meters stopped because the program addressed two fields with one name; the program was corrected, not the page.

A program clicked, not a person. The four minutes are an estimate. The walk with a real projector: **NOT EVALUATED**.
