# 07. From a flag to a decision

## States

```mermaid
stateDiagram-v2
  [*] --> New: check finds it
  New --> Open: acknowledged
  New --> Investigating
  Open --> Investigating
  Investigating --> Open
  New --> Closed: with a reason
  Open --> Closed: with a reason
  Investigating --> Closed: with a reason
  Closed --> Open: reopened, with a reason
```

"Closed" is either **resolved** or **dismissed**. In the code: `DETECTED`, `OPEN`, `INVESTIGATING`, `RESOLVED`, `DISMISSED`.

## Who may do what

| Action | Roles | Extra rule |
|---|---|---|
| Read | All members with reading rights | |
| Run the check | Those who may enter data | |
| Acknowledge, look into, assign, comment | Those who may enter or review | Only a member can be assigned |
| Resolve, dismiss, reopen | Those who may review | Needs a reason. **Resolving and dismissing: not by the person who entered the records behind the flag** |

## What a flag tells

| Question | Answer in the record |
|---|---|
| What, when, where | Rule in words, month, plant, energy, scope |
| How much | Recorded value, expected value or range, difference |
| Which records | List with period, amount, unit, meter, evidence, state |
| Which rule | Name, version `carbonos-anomaly-1/records-1`, hash of the data |
| How sure | A sentence for each rule on what it cannot know; "proves neither an error nor fraud" on every page |
| What next | One or two steps for each rule, such as "look for the bill or meter reading of this month" |
| What happened so far | Every step with person, time, comment and document |

A chart shows the month among the thirteen before it and up to six after it.

## No flag twice

Rule, plant, energy, month and recorded value give one fingerprint. The database refuses a second row with the same one.

| Case | What happens |
|---|---|
| Check again, nothing changed | No new flag |
| Dismissed, value unchanged | Stays dismissed |
| Dismissed, value changes and is still unusual | A new flag |
| The reason disappears, for example the bill is approved | Marked "no longer applies". **A person still closes it** |

## What a flag cannot do

- It writes nothing to the ledger, changes no total and starts no restatement. A test compares every ledger row before and after all steps.
- A wrong record is corrected where all records are corrected, and a second person approves the correction.
- Nothing runs by itself. The check runs when somebody presses the button. **There is no notification, no schedule and no sensor.** The page shows when the last check was and whether records changed since.

## History

Each step is an event in the audit trail with its hash chain. An event cannot be edited or deleted; a changed chain is found by the existing check.

## Two people at once

A step starts from the state the person saw. If somebody else was faster, the answer is `ALERT_MOVED_ON` and the page asks to load again.
