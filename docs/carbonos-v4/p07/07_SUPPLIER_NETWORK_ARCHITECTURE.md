# 07. Supplier network

## Two organizations, one narrow door

A supplier is not a guest in the buyer's workspace. It has **its own organization** with its own people and documents. The two sides are joined by a relationship that both have agreed to.

```mermaid
sequenceDiagram
  participant B as Buyer
  participant S as Supplier
  B->>S: Invitation (7 days, one address, once)
  S->>B: Accepts the consent text
  B->>S: Request: items, units, period, boundary
  S->>S: Draft, only visible to the supplier
  S->>B: Shares single documents
  S->>B: Sends version 1
  Note over B: Checks find, a person decides.<br>Not the person who asked
  B->>S: More evidence needed / accepted / rejected
  S->>B: Version 2
  Note over B,S: Either side can end it at any time
```

## Rules

| Matter | Rule |
|---|---|
| Invitation | Code shown once, stored as a hash, valid for 7 days, for one **verified e-mail address**. The link alone opens nothing |
| Wrong, used, expired or foreign code | One and the same answer, so nobody can find out which addresses exist |
| Directory | **There is none.** A buyer sees its own suppliers, a supplier its own buyers |
| Consent | The supplier's administrator accepts a text with a version number. The version is stored |
| Buyer A and buyer B | See nothing of each other, not even that the other exists |
| Verification of a supplier | "Not checked", "identity checked" or "evidence checked", set by a person with a note. **No score, no seal** |
| Demonstration and real organizations | Cannot be linked |

## States of a request

Open → answered → more evidence, incomplete, rejected or accepted. Every version stays; nothing is overwritten. The same submission sent twice gives one version. A second reviewer at the same moment gets a conflict. A new version is possible only after a decision about the last one.

## What the supplier decides

- **Which document** the buyer sees, one by one, and for how long. A document taken back is closed at once.
- Whether an answer is **confidential**. Then only owner, administrator and controller of the buyer can read it. Contributors, auditors and viewers see that it exists, not what it says.
- When the relationship ends.

## After the end

| The buyer loses | The buyer keeps |
|---|---|
| Submissions, notes, files, findings | Its own decision with the figures it accepted |

The supplier is told this before it accepts. A buyer must be able to explain a figure in its report later.

## Tables

`esg_supplier_link`, `_request`, `_submission`, `_decision`, `_share`, `_proposal`. Only the link and the share can change, and only to be accepted, ended or taken back. Rules in the database: [12](12_SECURITY_PRIVACY_AND_TENANT_ISOLATION.md).

## Not built

- Sending e-mails: the buyer passes the invitation on. No mail service is approved.
- Chat, reminders, and questions to many suppliers at once.
- A public profile of a supplier.
