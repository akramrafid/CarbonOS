# 11. Quality of readings and calibration

Method: [04](04_MEASUREMENT_METHODS.md). Code: `inference/esg_rag/meter_quality.py`, version `meter-quality-1`. Tests: `tests/test_esg_p09_rules.py`.

A reading is never changed. It gets a state each time it is used:

| State | When | Used for energy |
|---|---|---|
| Valid | Passed the rules, and an approved certificate covers the day | Yes |
| Not calibrated | Passed the rules, no certificate | Yes, and it is said. Never for the ledger |
| Suspect | Jump or constant value | No, shown apart |
| Invalid | Physically impossible | No |

A missing reading is no state. It is a stretch of time that is "not measured", and never zero.

## Rules

| Finding | Rule | Needs |
|---|---|---|
| Impossible | Outside what is physically possible or what a person entered; for a counter: one reading that fits neither neighbour while the neighbours fit each other | Nothing, or the highest value |
| More than possible, counter fell | The step between two readings. Both readings stay, the step is **unknown** | Highest amount in an hour; digits of the counter |
| Constant value | Same value longer than allowed, value not zero | A time that a person entered |
| Jump | Faster change than possible | A limit that a person entered |
| Missing | More than 2.5 times the usual distance | Usual distance |
| Late | Received more than an hour after it was measured. A remark only | |
| Clock | Median of the last 5 messages is more than 2 minutes off | |

**A rule without its limit is not applied, and the page names it** under "Not checked, because a limit is missing". The software does not guess whether a constant voltage is a fault.

## How well the rules find faults

| Test | Result |
|---|---|
| Four faults planted in the invented factory (gap, constant temperature, impossible value, use at night) | All 4 found with the right time. Nothing else opened an incident |
| Limits, one step below and above each | `test_esg_p09_rules.py` |
| Errors planted in the code of the rules | Part of the 60 in [19](19_FAULTS_AND_VERIFICATION.md) |
| **Faults of real meters** | **NOT EVALUATED.** None were recorded |

A share of found faults for real sensors is therefore not stated.

## Calibration

| Question | Answer |
|---|---|
| Can a simulated device be calibrated? | No, the service refuses: "Nobody can calibrate a device that does not exist" |
| What does a certificate need? | An approved document, laboratory, number, first and last day, and an approval by a second person |
| What if it states no uncertainty? | "Accuracy not known". The class printed on a meter is not used |
| Is a value corrected? | The correction between test points is calculated and tested, but **not applied to any figure**. Doing so is a decision that needs a real certificate |
| Slow drift | One sensor alone cannot show it. A bill, a second meter or a calibration can |

**No real certificate exists here.** Accuracy of any meter: **NOT EVALUATED**.
