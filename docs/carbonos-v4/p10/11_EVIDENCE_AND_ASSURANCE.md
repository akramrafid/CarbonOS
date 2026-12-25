# 11. Reviews, outside opinions and the project file

> An internal review is no validation and no verification. An opinion written in CarbonOS is not one either: the program does not know whether the reviewer is accredited.

## Inside the organization

| Step | Rule |
|---|---|
| Accept or return a record | Never by its author. One decision for each version |
| Assign | An administrator names a member and a task |
| Comment | Everybody who can see the project |
| Ask for a correction | A reviewer. It stays open until the answer was accepted by somebody other than its author |
| State an interest | Needed before the review can be closed. With an interest, the person cannot close it |
| Close the review | Nobody who wrote a part of the project |

While a review runs, description, method, baseline, additionality and risk are fixed.

## A reviewer from outside

```mermaid
sequenceDiagram
    participant O as Owner's organization
    participant C as CarbonOS
    participant R as Reviewer's organization
    O->>C: Freeze the project file
    C-->>O: Fingerprint
    O->>C: Invite a person by address, for some days
    C-->>O: Link, shown once
    Note over O,R: The owner hands over the link. CarbonOS sends nothing
    R->>C: Open the link, signed in with that address
    C-->>R: This one file, read only
    R->>C: Opinion about this fingerprint
    C-->>O: Opinion. The owner cannot change it
```

- The link opens once, within seven days, only for the invited and confirmed address. Every other case gets the same answer.
- The opinion is stored under the **reviewer's** organization. The database refuses it when its author is a member of the owner's organization, or when no open invitation for exactly this file exists.
- Its three results are: findings open, comments only, no further comments. There is no "approved" and no "verified".
- Either side can end the access. The file is then closed to the reviewer, and the opinion stays.

**What "signed" means here.** The roadmap asks for decisions "signed by an identity outside the developer's tenant". The opinion is bound to the reviewer's own sign-in and to the fingerprint of the file. It is **not** a cryptographic signature that could be checked without CarbonOS.

## The project file

A frozen copy of everything known about the project: conditions, gaps, evidence with fingerprints, findings, units, history. It comes as JSON or as a table.

| Kept out | Why |
|---|---|
| Places and outlines, titles of satellite and field records | A title can name a plot or a person |
| Names of people of the organization. They become "Person 1", "Person 2" | Privacy |
| The documents themselves | Only their fingerprints are in the file |
| What-if calculations | They are no evidence |

The file lists its own **gaps**. A cell that could start a formula in a table program is made harmless. A file whose content no longer fits its fingerprint is not given out.

**Limit.** Free text is copied as it was written. If somebody writes a place or a name into a description, it is in the file. The page says so before freezing.

## Statement of an outside body

When a real validation or verification body wrote a statement, a person records it with the body's document. A second person accepts the document first. The page shows "a positive statement was recorded" and names who recorded it. An example project cannot have one.

## History

Each step, decision and comment has a number without gaps and cannot be changed. Beside it, the audit chain of P02 holds each action with the fingerprint of the one before.
