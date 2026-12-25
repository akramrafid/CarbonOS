# 14. Incidents

Code: `inference/esg_rag/meter_incidents.py`. An incident is a question for a person, not proof of a defect.

## Life

```mermaid
stateDiagram-v2
  [*] --> New: found by a rule
  New --> Seen: somebody confirms
  New --> Investigating
  Seen --> Investigating: a member is asked
  Investigating --> Seen
  New --> Closed: second person
  Seen --> Closed: second person
  Investigating --> Closed: resolved or dismissed,<br/>with outcome and reason
  Closed --> Seen: opened again
```

| Rule | |
|---|---|
| Who closes | A reviewer who neither registered the meter nor wrote its settings |
| What closing needs | An outcome (defect confirmed, fault in the data, expected, not explained) and a reason |
| One open case for each meter and rule | Further findings are added to it |
| After closing | The same finding does not open a new case. A later one does |
| A silent gateway | One case, not one for each meter |
| Overdue | High 1 day, medium 3, low 14. Shown on the page |
| History | Every step with person, time and reason, append-only |

## What opens one

| Severity | Rules |
|---|---|
| High | Gateway silent, message changed, signature refused, impossible value, counter fell, more than possible, limit of a person exceeded |
| Medium | Meter silent, clock wrong, constant value, use outside working hours, parts exceed the whole, differs from the bill |
| Low | Jump, readings refused, certificate or key ends soon |

The experimental rule "unusual" ([07](07_FLAG_TEST_PROTOCOL.md)) opens none.

## Limits

- *(Until P09-R01, which added [checks by a timer](../p09-r01/07_AUTOMATED_INCIDENTS.md) for simulated meters.)* **The check runs only when a person presses the button.** It looks at the last seven days. There is no timer, so a silent gateway at night is seen in the morning. The page says so.
- **Nobody is notified** by mail, telephone or message. That needs addresses and an approval of the owner.
- Nothing switches a machine. CarbonOS must not be used as a safety system.
- Failures of machines are not predicted: there are no recorded failures to test it with.
- Outcomes are counted, so that a rule with many false alarms can be seen later. With invented data the counts say nothing.
