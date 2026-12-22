---
name: modernisation-tshirt-sizing
description: 'Use when estimating modernisation t-shirt sizing, S/M/L/XL, 6-R strategy, change depth, AI token effort and human effort from app catalogues, target state and LOC. Asks for missing target state or manual LOC and accounts for database and integration changes without double counting - Brought to you by LegacyAppMod/Shared'
argument-hint: "application=... option=... [source-root=Assessments]"
---

# Modernisation t-shirt sizing

## Overview

Classify an agreed modernisation option by 6-R strategy, dominant work archetype,
relative delivery size, change depth and evidence confidence. Report AI token-work and
human-work indicators separately. These are uncalibrated relative indices, not
token counts, person-days, cost or elapsed time.

Use the [rubric](./references/sizing-rubric.md) before assigning points and the
[compact output template](./assets/result.template.md) for the human result.
The [input contract](./references/input-contract.md) and
[input template](./assets/input.template.json) define the detailed manifest.
See [framework validation](./references/framework-validation.md) for checks
and limitations.
This is a supplementary sizing workflow, not an architecture-options package,
an implementation plan or a replacement for existing assessment contracts.

## Prerequisites

* Python 3.11+ with its standard library; no package installation is required.
* Application catalogue, current state, target state and LOC evidence, generally
  under `Assessments`; verify alternative source locations with the user.
* An identified application, option, component boundaries and source revision.
* Explicit acceptance of the provisional rubric before sizing a real option.

Keep generic instructions, templates, contract/validation documentation, scorer
and synthetic tests in this skill. Generated application-specific manifests,
results, rationale and manual answers belong in
`Assessments\sizing\<application>\<option>\<run-id>` within each repository.
Source evidence generally remains under `Assessments`. Verify another source
root with the user when needed; never silently relocate existing evidence.
External sources need an authorised provenance-preserving export into the
workspace. Protected briefs and compiled assessment runs remain unchanged.

## Quick start

Invoke `/modernisation-tshirt-sizing` with an application and target option.

1. Discover the relevant artefacts under the default `Assessments` source root;
   verify a user-supplied alternative when needed. Do not assume one assessment
   layout. Reuse stable catalogue IDs and record exact artefact
   paths, revisions and locators. Follow the input fallback procedure below
   for missing target state or impractical LOC measurement. Missing evidence
   is unknown, not zero.
2. Confirm the scope, target, exclusions and provisional rubric using the user
   question tool. Cite the decision record. A recommendation is not a confirmed
   target. Compare distinct target alternatives in separate manifests.
3. Use this skill's input template and contract. Create a collision-free run at
   `Assessments\sizing\<application>\<option>\<run-id>` and write the completed
   input there. Do not edit the generic template into an apparent real assessment.
4. Describe each component's current-to-target gap and disposition. Use
   Microsoft's six categories plus the programme's separate `Re-architect`
   extension. Preserve hybrid dispositions by component. Never multiply effort
   by the disposition label. Include the explicit `modernisationStrategy`
   summary in every result, not only component dispositions or change depth.
5. Review all six catalogue dimensions using the rubric's impact table.
   Record total and affected counts, applicability, exclusions and uncertainties
   in the detailed evidence. Counts guide decomposition; they do not earn points.
6. Form a non-overlapping change ledger. Each row has a component, deliverable
   key, affected catalogue IDs, evidence and acceptance boundary. Group
   repetitive/generated objects; split genuinely different transformations.
   Include discovery, regression, data reconciliation, security assurance,
   deployment, cutover and rollback where in scope.
7. Assess baseline, database and integration work together. Add incremental
   work once, or widen an existing row; never both. Database rules, direct SQL
   consumers and integration contract testing must not disappear between rows.
   Complete the mandatory registry reconciliation below before asserting coverage.
8. Assign separate AI-work and human-work low/high anchors. Unknown work gets
   null bounds. Add justified uncertainty rather than guessing that old systems
   are inherently more complex. Review overlaps manually and record open issues.
9. Run the scorer below. Correct invalid inputs rather than bypassing checks.
   The scorer verifies registry item coverage, ledger links, arithmetic and
   provenance locations, not the truth of decisions, genuine consent or semantic
   completeness/non-overlap.
10. Persist the JSON result and a concise narrative alongside its input under
    the generated `Assessments\sizing` run. Follow the compact output section below. Keep the detailed
    counts, decisions and mappings in the JSON/evidence, not a long summary.
    A withheld or exceeds-rubric result is a valid outcome, not a failed reason
    to invent a size.

## Mandatory database registry reconciliation

The manifest is version 1.1. Do not silently relabel a 1.0 input: add a reviewed
`databaseReview`. Missing review cannot be replaced by setting completeness
booleans true.

1. Establish database scope from current/target evidence: `none`, `compatibility`,
   `migration` or `unknown`, with a rationale. A changed provider or database
   behaviour needs compatibility work even if data is not physically moved.
2. Read all six registries for each in-scope component: business rules, entities,
   data objects, features, integrations and dependencies. Include database-only
   objects; do not treat ORM mappings as the full schema. Register the source
   evidence and review every stable item ID. Missing registries remain a gap;
   use an explicit empty registry only when evidence establishes no items.
3. Follow rule/entity/feature/contract/integration/dependency cross-references.
   Determine where each rule executes: application, database, both or unknown.
   Inspect cited SQL/schema artefacts where available for stored procedures,
   SQL functions, triggers, computed columns, constraints, default/sequence and
   identity behaviour, indexes, backfills and database-specific semantics.
   A business-rule `trigger` field is not evidence of a SQL trigger.
4. For every item record one outcome with a source/target-grounded rationale:
   `work`, `unchanged`, `not-applicable` or `unknown`. A `work` decision must map
   to existing work-area IDs with the same component, its catalogue ID and its
   registry evidence ID; those rows must include `database` in `impacts`.
   Include all affected concerns in the rationale, not just the first one.
5. Add or widen distinct work for translating embedded rules, preserving types
   and constraints, reconciling historical data, adapting consumers, query and
   contract regression, assurance and cutover/rollback as applicable. Preserve
   business outcomes even if the logic moves out of the database. Review direct
   SQL consumers as both database and integration scope, but score them once.
6. Several registry decisions may map to the same delivery area. That area is
   counted once; do not create an extra charge per rule, entity, registry or tag.
   A no-change decision must explain why the target preserves behaviour and
   where any required validation is covered. Do not use it to omit required work.
7. Leave absent SQL/live-schema/consumer evidence explicit. Missing, unreviewed,
   unmapped or unknown database concerns withhold the full size even when manual
   gates are true. Known subtotals remain available. Ask for clarification or
   evidence; do not invent procedures or claim absent procedures from silence.

The scorer inventories IDs from JSON or the existing ID-first block/inline YAML
registry layout. It does not semantically interpret SQL or YAML descriptions.
Unsupported layouts require an authorised provenance-preserving JSON export,
not an empty success-shaped fallback. Human/source review still checks whether
the recorded decisions and scope are truthful and complete.

## Compact output

Use the [output template](./assets/result.template.md): one four-row table for
archetype, size, change depth with explicit 6-R strategy, and confidence.
Put rationale underneath in at most five short bullets: scope/strategy, effort,
database, integrations and confidence. Include the separate relative AI/human
indicators in the effort bullet; never invent numerical tokens or person-days.
Show size intervals, withheld status and known subtotals honestly. Link the
detailed input/result JSON for registry mappings, counts and evidence rather
than expanding the summary into a second technical report.

## Input discovery and user fallbacks

Use the user question tool for these decisions, not a plain-text question.
Reuse already supplied answers and confirmations; do not ask for them again.
If both inputs are missing, collect them in one focused form.
Search `Assessments` first unless the user has supplied another source root.
When the required source folder is absent or evidence lives elsewhere, ask the
user to confirm the location and record it in the run's decision evidence.
Do not make the user move valid source artefacts merely to satisfy the default.

### Target state

1. Look for an applicable `target-state` folder under the confirmed source root
   (default `Assessments`), including
   application-specific subfolders. Match folder names case-insensitively;
   accept equivalent `target_state` or `Target State` spelling.
2. Read its target artefacts and check application, option, revision and approval
   status. An empty folder, a generic reference or an unapproved recommendation
   is not a confirmed application target. Ask the user to select when applicable
   targets conflict; never choose one silently.
3. If no usable target is found there, ask the user to supply the target state
   or identify its existing artefact. Ask for the intended architecture/stack,
   database destination or retention, integration changes, hosting and retained
   versus rebuilt components. Allow "not decided"; do not force a technology.
   An existing confirmed target elsewhere may be offered for confirmation
   rather than discarded or silently substituted.
4. Persist a user-supplied target in a `target-state` subfolder of the new sizing
   run under `Assessments\sizing`. Record the answer, date, scope, decision status and
   known source revision. Reference that file with role `target-state`; record
   actual user approval separately with role `decision`. A proposed target is
   not approval: keep `targetConfirmed` false until explicitly confirmed.
5. If the user cannot provide or confirm a target, retain the open question,
   withhold the full size and avoid inferring the 6-R strategy from LOC or age.
   Do not use the template's Retain placeholder as an assessed strategy.

### LOC

1. Reuse an existing applicable LOC artefact at the confirmed source location. If none is
   available, use an existing read-only measurement tool only when practical.
2. If measurement is unavailable, blocked, too costly or otherwise impractical,
   stop retrying and ask for manual entry. Accept a non-negative integer count
   or a low/high range, with a choice of measured, approximate or unknown.
   Request the application/components covered and known generated/vendor/test
   inclusions or exclusions. Source revision and affected-code counts may be
   unknown; do not require the user to invent them.
3. Persist the response as `loc-manual.json` in the sizing run under
   `Assessments\sizing`. Include `origin: "user-provided"`, count/range (null when
   unknown), accuracy, date, scope, known revision and exclusions. Validate
   integer counts, non-negative values and low <= high. Reject conflicting
   count/range entries and ask the user to correct them.
4. Reference a usable manual record with role `loc`. Label it user-provided,
   never automatically measured or independently verified. An approximate
   count/range is usable context, not a size multiplier; explain its uncertainty
   and lower confidence when material. Unknown revision does not satisfy source
   alignment without other evidence.
5. If LOC remains unknown or the user declines, record the gap but do not
   reference a null-valued record as satisfying the LOC requirement. Publish
   known work subtotals with the full size withheld. Do not treat unknown as zero.

## Parameters reference

Paths are supplied to the scorer, not inferred from application names.

| Parameter | Meaning |
|---|---|
| `input` | Completed application-specific JSON manifest under `Assessments\sizing` |
| `--workspace` | Repository root; evidence uses repository-relative paths at confirmed locations |
| `--output` | New JSON result path under `Assessments\sizing`; existing files are refused |

## Script reference

Run from the skill directory, substituting actual workspace and run paths:

```powershell
python .\scripts\score.py "C:\workspace\Assessments\sizing\app\option\run\input.json" --workspace "C:\workspace" --output "C:\workspace\Assessments\sizing\app\option\run\result.json"
python -m unittest discover -s .\tests -p "test_*.py"
```

The script is platform-independent Python; use native path separators.
It performs no network calls, imports no assessed application code and never
modifies source evidence. Exit 0 means the supplied input was processed, not that
the application has an estimable size. Inspect `status` and `limitations`.
Invalid configuration, missing files and malformed data return exit 2 with an
explicit error.

## Troubleshooting

* Missing or conflicting source, target or LOC evidence: publish the known
  subtotal and withhold the full size. Request the missing assessment artefacts.
* Confirmed Retain with no delivery work: mark not-applicable, not S. Retire
  can still require archival, retention, access revocation and decommissioning.
* An area exceeds anchor 13: decompose it into non-overlapping deliverables.
  A total beyond the largest band remains exceeds-rubric; never force XL.
* Low confidence is not extra work by itself. Capture bounded investigation
  work separately; leave unbounded implementation unknown.
* A pure rehost can be large because of operational scope; a narrow rebuild can
  be small. Explain the actual gap instead of correcting the label to fit a size.
* Do not convert existing architectural complexity points into token forecasts.
  The new AI/human indices are separately assessed, supplementary judgements.

> Brought to you by LegacyAppMod/Shared
