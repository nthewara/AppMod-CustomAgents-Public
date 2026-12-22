---
name: modernisation-options-assessment
description: "Use when comparing modernisation targets, seven programme dispositions, report presentation and complexity - Brought to you by LegacyAppMod/Shared"
---

# Modernisation options assessment

Compare evidence-backed alternatives at assessment level, without tasks or a
delivery schedule. Load `assessment-artifact-contracts` for schemas and review
records. A final evidence package and confirmed persistent brief are prerequisites.

## Procedure

1. Verify the brief's application, package run, revisions, user confirmation and
   target alternatives. Reject missing confirmation before analysis. Do not
   duplicate comprehensive source assessment or silently repair input packages.
2. Use Microsoft's [6 Rs](https://learn.microsoft.com/en-us/azure/app-modernization-guidance/plan/the-6-rs-of-application-modernization)
   plus the programme's explicit seventh category, `Re-architect`:
   Rehost (hosting change without code change), Replatform (minimal code/platform
   change), Refactor (existing-code change without major external-behaviour change),
   Rebuild (start over/reimplementation), Retire (decommission), Retain
   (deliberate deferral) and Re-architect (fundamentally change component boundaries,
   interactions or architectural patterns while evolving the existing application).
   Distinguish Refactor's local code improvements from Re-architect's structural
   changes, and Rebuild's reimplementation. Explain mixed cases by component.
   This programme extension does not redefine Microsoft's published six categories.
   Preserve original labels such as `Rearchitect` and `re-architect`, mapping them to
   the canonical `Re-architect` value. Replacement remains an explicitly described
   sourcing/change decision, not an eighth category; never force an unsupported mapping.
3. Compare relevant baseline/do-minimum, like-for-like, pragmatic and confirmed
   ideal options. Merge equivalent alternatives with an explicit explanation and
   retain their confirmed option IDs. Explain non-applicable options rather than
   manufacturing estimates. Business need must support Retire; do-minimum fixes
   are not necessarily pure Retain.
4. Represent each hybrid option with a `componentDispositions` entry for every
   in-scope component. Explain boundaries; do not force an application-level label
   through a priority rule.
5. Assess runtime/dependencies, code/architecture, data, integrations, identity,
   security, hosting and operations where relevant. Cite current-state source
   evidence and official target capability/support references. Explain expected
   risk reduction separately from verified remediation and remaining unknowns.
6. Rank using confirmed priorities without invented weights. Rehost does not
   automatically remove code vulnerabilities. Qualitative operational/cost
   implications need evidence/assumptions; no priced TCO or compliance claims.
7. Estimate coarse capability/component change areas using the
   [complexity rubric](./references/complexity-rubric.md). Include integration,
   validation, migration and operations. Record evidence, drivers, confidence,
   assumptions and further assessment needs. Never convert points to agent time.
8. Build the [eight-section options report](./assets/assessment.template.md), the
   [HTML presentation](./assets/assessment.template.html) and canonical structured
   package using the [presentation guidance](./references/report-presentation.md).
   Every relevant option explains applicability, benefits, required changes,
   complexity, migration risk, dependencies and limitations. Add proposed measurable
   success criteria with baseline (null if unknown), target, verification method,
   evidence and confirmation state. Never invent numeric thresholds or passing results.
   Inherit reviews with qualified IDs and provenance. Material
   conflicts withhold affected conclusions/estimates, not run completion.
9. Validate using the contracts skill; explicitly distinguish manual checks from
   an executed validator. Report usable outcomes and outstanding decisions.

## Application assessment report and plan on a page

The agency-facing ten-section report, plan on a page, best-practice scorecard,
AI-credit ledger and portfolio site are produced by the separate
`application-assessment-report` skill from this skill's final packages. Its effort
bands come from this skill's [complexity rubric](./references/complexity-rubric.md).

## Exclusions

These are excluded:
* implementation tasks, sprint backlogs, schedules and RACI;
* deployment;
* priced Azure estimates and ROI/TCO;
* decks.

Effort appears only as T-shirt bands with skill profiles and roles. Bands never
become hours, durations, dates, FTE or currency. Policy mapping uses the
authoritative policy packs of the `application-assessment-report` skill; it is not
guessed policy or compliance certification.

> Brought to you by LegacyAppMod/Shared
