---
description: "Template for a new policy pack. Copy to <pack-id>.md and fill in from authoritative, published sources only."
---

# Policy pack: <Organisation or jurisdiction> (`<pack-id>`)

Use for <who>. Select it with `"policyPack": "<pack-id>"` in
`.github/assessment-report-config.json`.

## Frameworks

Declare these in `practiceAlignment.frameworks` alongside the core frameworks
(`WAF`, `ISO25010`, `WCAG`) from the [scorecard rubric](../scorecard-rubric.md).
Every framework needs a published `https` reference and a version. IDs are short,
upper-case and unique.

| ID | Framework | Why it is used |
|---|---|---|
| `<ID>` | [<Policy name>](https://<authoritative-url>) | <Why it is mandatory or relevant> |

<State where maturity or compliance ratings must come from (normally the
organisation's own assessment). Code shows risk indicators, never certification.>

## Clauses added to each dimension

List the clauses the pack adds to each of the ten fixed dimensions. Write `none`
where the pack has nothing to add. Every declared framework must be cited at
least once (the validator rejects declared-but-unused frameworks).

| Dimension | Added clauses |
|---|---|
| BP-SECURITY | |
| BP-CURRENCY | |
| BP-MAINTAINABILITY | |
| BP-INTEGRATION | |
| BP-RELIABILITY | |
| BP-OPERATIONS | |
| BP-PERFORMANCE | |
| BP-COST | |
| BP-DATA | |
| BP-EXPERIENCE | |
