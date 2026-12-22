---
name: assessment-reconciliation
description: "Use when reconciling CAST, Modernise CLI or custom assessments, comparing tool coverage and reviewing gaps - Brought to you by LegacyAppMod/Shared"
---

# Assessment reconciliation

Normalise heterogeneous reports into a traceable application assessment without
equating tool outputs, scoring unknowns as safe or losing conflicting claims.

## Prerequisites

Load `assessment-artifact-contracts` for canonical schemas and shared review/brief
templates. Inputs and source remain read-only. No scanner installation or execution.

## Procedure

1. Establish one application's boundaries. Prefer supplied paths; confirm ambiguous
   roots. Record inaccessible/unsupported reports, metadata gaps and revision
   mismatches. Never infer a match from recency or filenames.
2. Inspect report structure using the [format guidance](./references/input-formats.md).
   Preserve tool version, rules, assessment scope, locators, original labels and
   original finding IDs. Deduplicate only equivalent claims with all provenance.
3. Inventory first-party components/languages, integrations and deployment
   boundaries from available source. Exclude generated/vendor/build trees from
   first-party review, but retain manifests/lockfiles as dependency evidence.
   Retain distinct deployed variants; report inventory incompleteness. Apply the
   [repository-topic checklist](./references/repository-topics.md) and record topic
   coverage separately in the readable report so broad dimensions do not hide gaps.
4. For each component/language and each of the six contract dimensions, create
   `inputCoverage` rows for every assessment input, including inputs with no
   findings. Record `excluded`, `unsupported`, `unknown`, `included` or
   `not-applicable` scope separately from coverage status. Never infer an exclusion
   merely from silence. Missing scope is unknown.
5. Create consolidated `coverage` rows referencing contributing input-coverage IDs.
   Explain combined scope and residual unknowns; count unique consolidated cells,
   not the sum of duplicated tool checks. A manual check may add evidence but must
   remain recognisable as manual/heuristic, with its actual scope and limitations.
6. Distinguish differences in revision, scope, rules or definitions from genuine
   contradictions. Preserve competing claims. Suggest evidence-backed resolutions,
   never majority vote or a preferred-tool default. User acceptance does not prove
   a technical claim; only resolution evidence can mark a conflict resolved.
7. Perform bounded manual review of gaps where reliable interpretation is possible:
   state selected files, sampling rationale, checklist, language/vendor references,
   observed results and limits. No specialist/scanner means residual unknowns,
   not a fabricated equivalent assessment. Use partial/unassessed when appropriate.
8. Publish using the [reconciliation template](./assets/reconciliation.template.md)
   and shared review template. All discrepancies appear in the report; outstanding
   decisions additionally appear in To Be Reviewed. Retain resolved history in JSON.
   Withhold only affected conclusions and finish the run.
9. Prepare a draft persistent assessment brief through the contracts skill.
   Supplied targets take precedence. Otherwise propose a workload-appropriate
   Azure/.NET 10 hypothesis, frontend only if needed, for confirmation outside the
   Architect run. Do not invent acceptance or perform target-change estimation.

## Coverage interpretation

`assessed` describes the defined scope checked, not security assurance.
`partial` means incomplete checks; `unassessed` means no adequate check evidence;
`conflicting` means unresolved contradictory evidence; `not-applicable` requires
an explicit reason. Report totals alongside denominator, exclusions and sampling.

## Completion

Use the contracts skill to validate structure, cross-record links and coverage.
Disclose manual versus executed validation. Unsupported formats require an explicit
conversion request, not silent omission. Preserve inputs and earlier runs.

> Brought to you by LegacyAppMod/Shared
