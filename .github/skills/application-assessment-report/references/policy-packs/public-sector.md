---
description: "Policy pack: public-sector organisations in any jurisdiction (government cyber security policy and digital architecture standard, supplied by the agency)."
---

# Policy pack: Public sector (`public-sector`)

Use for government agencies in any jurisdiction. Select it with
`"policyPack": "public-sector"` in `.github/assessment-report-config.json` (pair it
with `"theme": "public-sector"` for unbranded public-sector styling).

This pack names the kinds of policy that usually apply, not a specific policy. Take
the actual policies from the confirmed brief or ask the agency. For repeated use in
one jurisdiction, copy [`_template.md`](./_template.md) to a pack of its own and
record the published policies there.

## Frameworks

Declare each framework that applies in `practiceAlignment.frameworks` alongside the
core frameworks (`WAF`, `ISO25010`, `WCAG`) from the
[scorecard rubric](../scorecard-rubric.md), using the policy's real name, version and
published `https` reference.

| ID | Framework | Why it is used |
|---|---|---|
| `GOV-CSP` | The government cyber security policy or control baseline that binds the agency | Mandatory public-sector cyber baseline |
| `GOV-ARCH` | The government digital service standard or architecture principles that bind the agency | Guardrails for agency digital services |

If either policy is unknown, unpublished or does not apply, do not declare it, leave
out its clauses below and say so in `limitations`. Never guess a policy or cite one
from another jurisdiction.

Maturity against the cyber baseline comes only from the agency's own assessment; code
can show risk indicators, not a maturity level.

## Clauses added to each dimension

Replace each topic with the matching clause of the declared policy. Leave out a topic
the policy does not cover. A declared framework must be cited at least once.

| Dimension | Added clauses |
|---|---|
| BP-SECURITY | GOV-CSP security controls; GOV-ARCH security by design |
| BP-CURRENCY | GOV-CSP patching of applications and operating systems |
| BP-MAINTAINABILITY | GOV-ARCH maintainable, reusable services |
| BP-INTEGRATION | GOV-ARCH open, documented APIs |
| BP-RELIABILITY | GOV-CSP regular backups |
| BP-OPERATIONS | GOV-ARCH operations and release |
| BP-PERFORMANCE | none |
| BP-COST | none |
| BP-DATA | GOV-ARCH data management; GOV-CSP information protection |
| BP-EXPERIENCE | GOV-ARCH user-centred, accessible design |

For BP-SECURITY, "Aligned" requires agency-confirmed maturity against `GOV-CSP`.
