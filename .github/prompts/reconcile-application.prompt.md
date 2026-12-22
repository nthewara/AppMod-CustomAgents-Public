---
description: "Reconcile application assessments and prepare a confirmed-target handoff for architectural comparison."
agent: Assessment Reconciler
argument-hint: "assessment paths, source roots + revision (commit SHA and basis), application boundaries, optional target hypotheses"
---

# Assess an application

## Before invocation: establish source revisions

The agents deliberately have no execution tool, so the invoking user or parent
session owns revision capture. For each source root, supply the revision and its
basis, captured read-only, for example:

```bash
git rev-parse HEAD
git status --porcelain -- <source-root>
git log -1 --format=%H -- <source-root>          # last commit that changed the root
git diff --name-only <scan-commit> HEAD -- <source-root>   # zero-diff proof when reports pre-date HEAD
```

Record the result as `sources[].revision` with a `revisionBasis` that cites these
commands. If a scanner report was produced after the last source-changing commit
and the zero-diff check holds, record report alignment as an evidence-backed
inference rather than unknown; state what cannot be proven (for example, whether
the scanner read uncommitted files). If no revision is supplied, the agent must
record it as unknown and withhold source-dependent estimates.

## Requirements

* Inspect the in-scope repository and supplied assessment results before drawing
  conclusions. Do not modify application source or run scanners.
* Follow the agent's required reconciliation/contracts skills, including repository
  topics, per-tool coverage, unsupported-language gaps and provenance.
  Resolve fallback skill reads from the workspace root under `.github/skills/`,
  using full workspace paths; never resolve them into a parent repository.
  Report inaccessible prerequisites explicitly instead of silently waiting.
* Accept existing CAST, Modernise CLI, Microsoft modernization canonical reports,
  verification receipts/fact documents and custom assessments where readable.
  Preserve original formats, labels and claims; expose discrepancies.
* Distinguish repository observations, reported findings, inferences, assumptions
  and facts that cannot be established from source. Do not invent missing details.
* Publish the reconciled package and outstanding review items even when affected
  conclusions must be withheld.
* Prepare a persistent draft brief with proposed target alternatives, constraints,
  priorities and rubric. Present it for user confirmation. Do not automatically
  start the Architect or claim the draft is approved.
* After the run, record the session's AI usage in an `ai-usage.json` ledger in the
  run directory, per the contracts skill. Mark it `not-recorded` with a reason if
  usage can't be captured.

## After the run: validate and receipt

The invoking user or parent session runs the contracts validator against the
saved package with `--workspace` and `--receipt`, storing the receipt in the run
directory (see the `assessment-artifact-contracts` skill). Until a receipt exists
the package's automated validation is `not-run`. Parity inventories are checked
with `modernization-parity-check/scripts/check_parity.py`.


## Separate next invocation

Before the Architect, optionally select the Target Architecture Grill agent (or the
`grill-target-architecture` prompt) to elicit and confirm target decisions from the
draft brief round by round; it emits the confirmed brief.

After explicit confirmation and digest recording, select Modernization-Architect-v2
with the evidence package and confirmed brief. Its options skill produces the
eight-section Markdown assessment, offline HTML and canonical local JSON.
It compares the seven programme categories, including Re-architect as an explicit
extension to Microsoft's six, without assuming a rewrite.

For a presentation deck, pass the Architect-v2 `assessment.md` (and its
`assessment.json`) to Modernization Deck Builder. The original Modernization
Architect is a CAST-only path that writes `reports/`; use it only when CAST
exports exist.

No Microsoft assessment runtime, scanner installation, implementation plan or
deployment is invoked by this prompt.
