---
description: "Best-practice alignment rubric, assessment-confidence rubric and assessment process stages."
---

# Scorecard rubric

`scorecard.json` holds two different things. Keep them apart in wording and layout:

1. **Best-practice alignment** (`practiceAlignment`) rates **the application** against
   recognised frameworks, today and as expected under the preferred option. This is
   the scorecard readers see first.
2. **Assessment confidence** (`dimensions`) rates **the assessment evidence**: how far
   the findings can be trusted. It drives `decisionReadiness` and is shown as a
   compact note under the alignment view, never as the headline.

## Best-practice alignment

Ratings are categorical: `aligned`, `partly-aligned`, `not-aligned`, `not-assessed`
(shown as "Not yet assessed"). Never add, average or turn them into a number or
percentage. Each dimension records:

* `current`: today, from cited evidence only;
* `target`: what the preferred option (`targetOptionId`) is designed to achieve if its
  conditions are met. It is a design expectation, not a measured result, so say so
  in `targetBasis`. Use `not-assessed` when the option does not address the
  dimension or the evidence can't support a view. With no preferred option, every
  target is `not-assessed`;
* `frameworkRefs`: the framework clauses the rating is judged against;
* `confidence` (`high`, `medium`, `low`), `finding`, `businessImpact`, `evidence`;
* `nextAction`, required when `current` is `not-aligned` or `not-assessed`.

Declare every framework cited in `frameworks` with its version and an `https`
reference. Two sets of frameworks are used.

**Core frameworks** apply to every application:

| ID | Framework | Why it is used |
|---|---|---|
| `WAF` | [Microsoft Azure Well-Architected Framework](https://learn.microsoft.com/azure/well-architected/) | Five pillars (Reliability, Security, Cost Optimization, Operational Excellence, Performance Efficiency); matches an Azure target |
| `ISO25010` | ISO/IEC 25010:2023 product quality model | Vendor-neutral software quality: maintainability, compatibility, flexibility, interaction capability, reliability, security |
| `WCAG` | [W3C WCAG 2.2](https://www.w3.org/TR/WCAG22/) | Accessibility of web user interfaces |

**Policy-pack frameworks** add the organisation's own mandatory policies (for example a
government cyber security policy or architecture guardrails). Use the pack named by
`policyPack` in `.github/assessment-report-config.json` or in the confirmed brief. Packs
live in [`policy-packs/`](./policy-packs/); the [public-sector pack](./policy-packs/public-sector.md)
is one example. A pack lists its framework IDs and the clauses it adds to each dimension
below. With no pack, use the core frameworks only and say so in `limitations`. Never
guess an organisation's policy: if the applicable policy is unknown, ask for it or
leave it out.

Do not claim compliance or certification with any framework. Maturity levels against
a policy baseline come only from the organisation's own
assessment; code can show risk indicators, not a maturity level.

| ID | Dimension | Judged against (core, plus the pack's clauses) | Aligned | Partly aligned | Not aligned |
|---|---|---|---|---|---|
| BP-SECURITY | Security and cyber compliance | WAF Security; ISO 25010 Security | Encryption on every connection, triaged and patched dependencies, verified code findings, agency-confirmed maturity against the pack's security baseline | Most controls present, with known gaps that have owners | Unencrypted channels, untriaged critical alerts or unpatchable components in use |
| BP-CURRENCY | Technology currency and supportability | ISO 25010 Flexibility; WAF Operational Excellence | Every runtime, framework and product in vendor support | Supported core with bounded, dated exits for unsupported parts | Material components past end of support with no exit |
| BP-MAINTAINABILITY | Maintainability and code health | ISO 25010 Maintainability | Modular, tested in CI, reproducible builds | Some modular, tested code alongside hard-to-change areas | Logic tangled across tiers, no working tests or reproducible build |
| BP-INTEGRATION | Integration and interoperability | ISO 25010 Compatibility; WAF Operational Excellence | Versioned, documented, secured APIs | Modern APIs alongside legacy protocols or shared-database coupling | Undocumented point-to-point, file or database coupling |
| BP-RELIABILITY | Reliability and recovery | WAF Reliability; ISO 25010 Reliability | Agreed recovery targets, tested restore and failover | Redundancy or backups exist but recovery is untested or targets unagreed | Single points of failure and no backup evidence |
| BP-OPERATIONS | Operations and release | WAF Operational Excellence | Automated, repeatable releases with monitoring and health-gated rollout | Some automation or monitoring | Manual releases with no monitoring |
| BP-PERFORMANCE | Performance and scalability | WAF Performance Efficiency; ISO 25010 Performance efficiency, Flexibility (scalability) | Agreed targets, measured and met | Targets or measurements, not both | Known capacity problems |
| BP-COST | Cost efficiency | WAF Cost Optimization | Cost baseline, ownership and optimisation in place | Partial baseline or ownership | No cost visibility |
| BP-DATA | Data governance and privacy | ISO 25010 Security (confidentiality) | Classification recorded, data flows and retention governed, sharing agreements in place | Some governance, with gaps in classification, retention or sharing terms | Sensitive data with no classification or governance |
| BP-EXPERIENCE | User experience and accessibility | ISO 25010 Interaction capability; WCAG 2.2 AA | Tested with users and against WCAG 2.2 AA | Partial testing or known accessibility gaps with owners | Known barriers with no plan |

Use `not-assessed` when the evidence covers none of the "Judged against" clauses. A
missing non-functional requirement is a reason for `not-assessed`, not `not-aligned`.

## Assessment confidence

Ratings are categorical (`strong`, `adequate`, `weak`, `not-assessed`) and always
rendered as text, never a numeric or composite readiness score. Apply the first rule
that matches, record the rule text in `scorecard.json`, and cite evidence.
`weak` and `not-assessed` require a next action.

| ID | Dimension | Strong | Adequate | Weak | Not assessed |
|---|---|---|---|---|---|
| SC-INTEGRITY | Evidence integrity | Executed validator passes for every package and recorded hashes/digests reproduce | Validator passes for the core chain, with stated non-blocking failures elsewhere | Core package fails validation or hashes don't reproduce | No executed validation |
| SC-TRACEABILITY | Source traceability | Every source has a revision and all report matches are `matched` | Revision known, some report matches inferred | Revision null or report matches unknown | No source inventory |
| SC-COMPLETENESS | Inventory completeness | Coverage ledger maps every enumerated controller/table/job/integration | Material areas enumerated with explicit exclusions | Sampled inventory with known unrepresented areas | No inventory |
| SC-ACCURACY | Sampled accuracy | All samples supported | At least 80% supported, remainder partial | Any unsupported or missing-path sample | No sampling performed |
| SC-COVERAGE | Assessment coverage depth | Most cells `assessed`, none `unassessed` | Mostly `partial`, no material `unassessed` dimension | Zero `assessed` cells or a material dimension `unassessed` | No coverage records |
| SC-SECURITY | Security and dependency evidence | Verified code and dependency findings with stated scope | Reported findings with scope, dependency scan present | Dependency scan empty or contradicted by known alerts; findings unverified | No security input |
| SC-TARGET | Target decision | Confirmed brief and an unconditional preferred option | Confirmed brief, conditional preference | Brief unconfirmed or confirmation invalidated | No brief |
| SC-SIZING | Sizing availability | All change areas estimated | Some areas estimated, the rest withheld with reasons | All change areas withheld | No options assessment |
| SC-REVIEWS | Open reviews | No open material reviews | Open reviews do not block the preferred option | Open material reviews withhold core conclusions | No review records |
| SC-AICOST | AI-cost transparency | Every contributing session recorded | Some sessions recorded, others marked with reasons | Ledger present but only snapshots or a minority recorded | No ledger |

Charts may place confidence ratings on ordinal rings for display only: Weak (inner ring),
Adequate (middle ring, drawn dashed as the "ready line") and Strong (outer ring);
`not-assessed` is a hollow marker at the centre. The rings are labelled with words,
never numbers. Renderers must not join the markers into an area, or compute or show
a total, average, percentage or any other numeric score from this mapping.

Overall `decisionReadiness`: `ready` only when no dimension is `weak` or
`not-assessed`; `not-ready` when SC-INTEGRITY, SC-TARGET or SC-SIZING is `weak` or
`not-assessed`; otherwise `conditional`. Explain the rationale in one sentence.

## Process stage

`processStage` shows where the application sits in the assessment process, so the
portfolio view is consistent across applications. Use the furthest stage whose
artifact exists and validates:

| Stage | Reached when |
|---|---|
| `inventoried` | A source inventory or registry exists |
| `reconciled` | A final reconciled evidence package exists |
| `brief-confirmed` | A confirmed assessment brief exists for that package |
| `options-assessed` | A final options assessment exists for the confirmed brief |
| `reviewed` | An end-to-end review exists for those packages |
| `plan-ready` | Report and plan on a page validate and no agency input of type `decision` remains open |
