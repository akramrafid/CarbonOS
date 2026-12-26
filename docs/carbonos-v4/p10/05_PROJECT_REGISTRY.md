# 05. The list of projects

> A project recorded in CarbonOS is **not** registered with any carbon standard. This sentence is on the page, in every answer of the service and in every exported file.

## What a project holds

| Part | Content |
|---|---|
| Fixed | Kind of project, facility, whether it is an example |
| Description | Name, summary, start and end, participants with their role, land outline from the Earth Observatory or a place in words |
| Method | Chosen method and version, answer to each condition with its evidence |
| Baseline, additionality, risk | See [06](06_MRV.md) and [09](09_RISK.md) |
| Periods, evidence, reports | See [06](06_MRV.md) |
| Outside | Statements of a validation or verification body and the number in a registry. Both need the body's own document, accepted by a second person |

Every change is a new version. The old one stays readable, and its fingerprint is checked when it is read.

## Stages

```mermaid
stateDiagram-v2
    DRAFT --> IN_PREPARATION: description accepted
    IN_PREPARATION --> UNDER_INTERNAL_REVIEW: all parts present, method in force
    UNDER_INTERNAL_REVIEW --> INTERNALLY_REVIEWED: nothing missing, second person
    UNDER_INTERNAL_REVIEW --> IN_PREPARATION: returned
    INTERNALLY_REVIEWED --> WITH_OUTSIDE_REVIEWER: reviewer invited
    WITH_OUTSIDE_REVIEWER --> MONITORING: outside validation recorded
    MONITORING --> CLOSED
```

From every open stage a project can also be suspended or withdrawn. There is no stage "registered", "certified" or "issued".

**What stops a step.** The page names each missing piece:

| Step | Stops when |
|---|---|
| To preparation | The description was not accepted by a second person |
| To internal review | Method, baseline, additionality, risk or period is missing; the method is not in force; something is counted twice |
| Internal review done | The method is not shown to apply; additionality or baseline has no evidence; permanence is not rated; one of eight risks was not looked at; a correction is open; the reviewer did not state an interest or has one; the reviewer wrote part of it |
| To an outside reviewer | Nobody was invited |
| To monitoring | No positive validation statement of an outside body is recorded |

An example project never gets past the outside step, because an example cannot have an outside statement.

## Who may do what

| Role | May |
|---|---|
| Viewer | Read. Places are hidden |
| Contributor | Write records, link evidence, propose units |
| Reviewer, auditor | Accept or return the work of others, ask for corrections |
| Administrator, owner | Also withdraw, close, assign people, invite an outside reviewer |
| Person limited to one facility | See and write only the projects of that facility. Steps that compare all projects are closed to them |

## Finding a project

Search by name, filter by kind and stage, in pages. The list shows what is missing instead of a score. Limits: 2,000 projects in an organization, 5,000 records in a project.

## Shown for every project

`creditable_tco2e` is always empty, with the reason. **No amount of reductions or removals is calculated** (decision D4 in [02](02_ARCHITECTURE_AND_DECISIONS.md)).
