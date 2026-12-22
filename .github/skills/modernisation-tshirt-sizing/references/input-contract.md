---
title: Modernisation sizing input contract
description: Reusable input, output and provenance requirements for application-specific sizing runs.
---

# Modernisation sizing input contract

Application catalogues, current/target state and LOC artefacts informing sizing
generally live under the workspace's `Assessments` folder. Verify alternative
source locations with the user rather than assuming or relocating them.
Generated application-specific sizing manifests, results and manual answers go
under each repository's `Assessments\sizing` folder, separate from the generic
skill assets. The user requested this output location on 2026-10-27.

Reusable workflow code lives in the
[sizing skill](../SKILL.md).
Its [rubric](./sizing-rubric.md)
defines effort anchors and their limitations. Invoke
`/modernisation-tshirt-sizing application=... option=...`.

## Storage and provenance

Keep generic templates, contract documentation, framework validation, scorer
and tests bundled in the skill, not inside application evidence/output folders.
Create a new `Assessments\sizing\<application>\<option>\<run-id>` per sizing run.
Store the completed input, result JSON, human-readable rationale and newly
collected manual answers together. Reference source catalogue, target and LOC
artefacts by workspace-relative paths without moving them. Use `Assessments`
as the default source root; verify another location with the user when needed.
Do not overwrite or re-label protected briefs or compiled assessment packages.

### Missing target state or LOC

First look for applicable target artefacts in a `target-state` folder beneath
the default `Assessments` source root or a user-confirmed alternative (including application-specific folders and equivalent
`target_state` or `Target State` names). If none is usable, the skill asks the
user to supply the target state or identify its artefact. Conflicting or
unconfirmed targets also require a user decision, not an assumed default.
Persist a manually supplied target in the new run's `target-state` subfolder
and reference it as target-state evidence. Record actual confirmation separately;
an answer describing a proposal does not itself approve it.

When LOC cannot be obtained practically, the skill asks for a manual count or
range, whether measured or approximate, scope and known exclusions. Persist it
as `loc-manual.json` alongside the input, with user-provided provenance and date.
Record unknown metadata as null. Do not claim automatic measurement or assume
unknown LOC is zero. A usable manual value can satisfy LOC context; a record
containing only an unknown value cannot. Unknown revision still needs source
alignment evidence. Approximation and material uncertainty must be disclosed.

These are interactive skill steps, not prompts performed by the CLI scorer.
If the user cannot supply required inputs, retain the known subtotal and withhold
the full size rather than forcing an answer.

The scorer's new output is a supplementary sizing record, not an evidence
package or architectural assessment conforming to another schema. No existing
schema has been changed. Import into other workflows only through an explicit
reviewed mapping. Do not convert existing complexity points to AI time/tokens.

Use the [compact result template](../assets/result.template.md)
for the human output: a four-row table, with 6-R strategy beside change depth,
then at most five short rationale bullets. The JSON retains the detailed audit.

## Input contract

Copy [input.template.json](../assets/input.template.json) into a new run folder and
complete it. The template deliberately withholds a size. All listed keys are
required; unexpected keys are rejected to expose misspellings.

| Field | Requirement |
|---|---|
| `schemaVersion` | `"1.1"`; older inputs need an explicit database review, not only a version edit |
| `application`, `option`, `scope`, `aiWorkflow` | Non-empty descriptions; one option per manifest |
| `exclusions` | Explicit out-of-scope work, including any component with no delivery work |
| `gates` | Eight booleans from the template; never assert confirmation without a cited decision |
| `evidence` | Entries with unique `id`, `role`, workspace-relative `path`, `revision`, `locator` |
| `components` | Non-empty array with unique `id` and canonical `disposition` |
| `workAreas` | Non-overlapping deliverables using the row contract below |
| `databaseReview` | Database change scope and per-component reconciliation of all six registries |
| `openQuestions` | Material uncertainties; each bounded scenario needs a rationale |
| `criticalPathNotes` | Owner approvals, test windows, external waiting and cutover constraints |

Evidence roles are `catalogue`, `current-state`, `target-state`, `loc`,
`decision` and optional `execution`. More than one file may have the same role.
Evidence files must exist inside the workspace, generally under `Assessments`
or a user-confirmed alternative. This includes manually collected records under
the generated `Assessments\sizing` run. Use the repository root as the CLI
workspace. The CLI enforces workspace containment, including
resolved symlinks, not genuine user consent to a source location. Confirming
source locations is the skill's responsibility. For external files, ask for a
provenance-preserving in-workspace export; never silently copy or move them.
Keep revisions and locators meaningful; a file hash alone does not establish
revision alignment or claim truth.

All roles except `execution` are prerequisites for a full size. Missing roles,
unmet gates or unknown work bounds produce an explicit withheld result and known
subtotal. Material open questions lower confidence; bounded estimates are allowed
only if their bounds and assumptions genuinely cover the uncertainty.

Database reconciliation is a separate enforced gate. Even when every manual
boolean is true, missing registry/item decisions, unknown database scope or
unmapped database work withhold the full classification.

The first seven gates establish scope/target/rubric agreement, source alignment,
catalogue and delivery coverage, and manual overlap review. `executionValidated`
is separate. It requires relevant execution evidence when true. Complete
assessment-only inputs reach at most Medium confidence; execution evidence can
support High, but calibration remains unvalidated.

### Database review

Version 1.1 requires `databaseReview`. Do not relabel an old 1.0 input without
performing the review; prior runs remain unchanged.

The review has exactly `change`, `rationale` and `registries`. Change is `none`,
`compatibility`, `migration` or `unknown`. A `none` decision still needs evidence
and complete registry review; it cannot contain mapped database work.

For each in-scope component, supply one registry entry for each kind:
`business_rules`, `entities`, `data_objects`, `features`, `integrations` and
`dependencies`. Each entry has `component`, `kind`, `evidenceId` and `items`.
The evidence must have role `catalogue` and point to the actual registry.
Consolidate split inventories into a provenance-preserving export before
reviewing them; do not silently omit a supplied registry.

Each item has `catalogueId`, `outcome`, `areaIds` and a non-empty `rationale`.
This illustrative entry is not a complete six-registry review or an application
estimate:

```json
{
  "component": "COMP-001",
  "kind": "business_rules",
  "evidenceId": "E-RULES",
  "items": [
    {
      "catalogueId": "BR-001",
      "outcome": "work",
      "areaIds": ["AREA-DB-RULES"],
      "rationale": "Translate the stored rule and verify equivalent results against agreed fixtures"
    }
  ]
}
```

| Outcome | Requirement |
|---|---|
| `work` | Link existing work areas with the same component, this catalogue ID, registry evidence ID and a `database` impact |
| `unchanged` | Explain why target behaviour is preserved and where any required validation is covered; empty area list |
| `not-applicable` | Explain why the item has no database impact in this option; empty area list |
| `unknown` | Identify the missing evidence; empty area list; full size is withheld |

The scorer inventories IDs from JSON roots matching the kind, or the existing
ID-first YAML list layout (including inline `{id: ...}` entries). JSON supports
arbitrary field order. Other YAML layouts require a reviewed JSON export; the
reader does not act as a general YAML parser or execute any supplied code.
An empty registry must explicitly contain an empty array, not a failed parse.

Every source item must have exactly one decision. Missing IDs and added source
IDs without decisions withhold the result. Unknown/duplicate IDs, invalid
references, contradictory no-change/work decisions or unsupported layouts are
configuration errors. Every database-tagged work area must be linked back from
a work decision. Several items can link to one area without multiplying its
points. Missing registry coverage for any component withholds the full size.
Declaring compatibility or migration without any mapped database work also
withholds the full size; an all-unchanged review cannot justify a database change.

Classifying the meaning of registry text and checking truthful no-change
rationales still require source review. Neither IDs nor completeness booleans
prove that a procedure, constraint or backfill is correctly interpreted.

### Change row

Each row requires exactly these keys:

```json
{
  "id": "AREA-001",
  "component": "COMP-001",
  "category": "entities",
  "depth": "Moderate",
  "deliverableKey": "persistence-provider-and-type-mapping",
  "description": "Adapt persistence provider and affected type mappings",
  "acceptance": "Mappings and precision/null/date compatibility pass the agreed checks",
  "catalogueIds": ["ENT-001", "DO-001", "DEP-001"],
  "evidenceIds": ["E-CATALOGUE", "E-TARGET"],
  "impacts": ["database"],
  "rationale": "Explain the affected scope, assumptions and each axis's low/high anchors",
  "ai": [3, 5],
  "human": [5, 8]
}
```

This is an illustrative row, not an estimate of an existing application.
Categories are `behaviour`, `contracts`, `entities`, `integrations`,
`dependencies`, `security`, `platform`. Depth is Shallow, Moderate or Deep.
Impacts can be baseline, database, integration, or a combination: tagging both
database and integration does not score a row twice.

AI/human bounds independently use 0, 1, 2, 3, 5, 8, 13 in ascending order, or null
for unknown. Zero needs a rationale; both axes cannot be `[0, 0]`.
One row may reference many stable catalogue IDs; shared IDs across distinct
deliverables do not imply duplicate effort. Duplicate row IDs or the same
normalised deliverable key within a component are rejected. Semantic overlap
still requires human review.

Each evidence entry has this shape, using actual existing paths:

```json
{
  "id": "E-CATALOGUE",
  "role": "catalogue",
  "path": "Assessments\\application\\registry\\domain-entities.yaml",
  "revision": "actual source revision or assessed export version",
  "locator": "ENT-001 and the documented coverage/exclusions"
}
```

The catalogue evidence must cover all six dimensions or explain non-applicability.
Preserve total/affected counts, source revisions and component coverage in the
referenced artefacts and narrative. LOC evidence must include method,
maintained/affected code and generated/vendor/test exclusions; it is context,
not a per-line effort multiplier.

## Output interpretation

| Field | Meaning |
|---|---|
| `status` | estimated, withheld, not-applicable or exceeds-rubric |
| `size` | S/M/L/XL only when both interval endpoints occupy the same band; otherwise null |
| `sizeRange` | Two band labels for a complete in-rubric interval; never collapse M-L to M |
| `modernisationStrategy` | Explicit 6-R `strategy`, distinct `dispositions`, `includesProgrammeExtension` and `targetConfirmed`; Mixed preserves hybrid scope |
| `databaseReview` | Source item decisions, ledger links, computed `coverageStatus` and blocking limitations |
| `archetype`, `changeDepth`, `confidence` | Requested dimensions with evidence reasons |
| `aiTokenWork`, `humanWork` | Known subtotals, full bounds when estimable and separate band ranges |
| `tokens`, `personDays` | Always null in this uncalibrated version |
| `estimateKind`, `unknownAreaIds`, `limitations` | Distinguish a full estimate from partial knowledge |
| `evidence`, `inputSha256`, `generatedAt` | Artefact hashes, exact input identity and UTC generation time |

The conservative delivery interval uses the larger of the two axes at each
endpoint. It does not sum token and human currencies. Thresholds are S 1-8,
M 9-21, L 22-55 and XL 56-144; above this is exceeds-rubric, not capped XL.
No-work Retain is not-applicable rather than S.

## Required summary

Use the four-row classification table in the output template. Combine depth and
the explicit 6-R strategy in one row, preserving Mixed component dispositions.
Underneath, use at most five short rationale bullets for scope/strategy, effort,
database, integrations and confidence. Include separate AI/human indicators,
manual LOC provenance, material unknowns and any critical-path waiting that
affects interpretation. Mark the result uncalibrated.

Keep the item-by-item database reconciliation, total/affected catalogue counts,
source revisions, target confirmation, detailed exclusions and evidence in the
linked input/result JSON and source artefacts. The simple presentation must
not hide withheld status or make a known subtotal look like a full estimate.

The scorer does not infer a catalogue, choose a target, prove scope coverage,
verify actual consent, or validate the truth of work estimates. Those remain
the skill's source-grounded assessment responsibilities.
