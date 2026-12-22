---
name: assessment-artifact-contracts
description: "Use when creating or validating assessment evidence, confirmed briefs, review records and options handoffs - Brought to you by LegacyAppMod/Shared"
---

# Assessment artifact contracts

Provide one canonical contract for both assessment agents. Use the
[JSON Schema](./assets/contracts.schema.json), not duplicated pseudotypes.
Version 1.2 adds the programme's `Re-architect` disposition, explicit option
applicability/benefits/migration risks/limitations, proposed success criteria and
the HTML artifact path. It replaces 1.1 and the earlier descriptive 1.0 contracts.
Do not silently relabel old packages; reconcile/migrate explicitly while preserving
the original. Brief changes require renewed confirmation and a new digest.

## Prerequisites

Agents need read/edit tools for generated outputs, not terminal access.
Executed validation is an external, read-only operation requiring Python 3.11+
and the dependency in [requirements](./requirements.txt). The validator never
imports application code, follows artifact-provided scripts or performs network IO.
Install dependencies only with user approval using the environment's package
management conventions. Skill loading does not grant tool permissions.

Execution is owned by the **invoking prompt or user**, not the agents:

* **Before a run**, establish each source's revision: either supplied by the user
  or captured read-only (`git rev-parse HEAD`, `git status --porcelain -- <root>`,
  and `git log -1 --format=%H -- <root>` for the last commit touching the root).
  Pass it to the agent with its basis. A clean tree at a recorded commit is
  `observed`; when report timestamps post-date the last source-changing commit and
  a zero-diff check holds, report alignment may be recorded as an inference with
  that evidence rather than left unknown. Record what cannot be proven (for
  example, uncommitted files a scanner may have read).
* **After a run**, execute the validator with `--workspace` and `--receipt` and
  store the receipt in the run directory. An agent without execution reports
  validation as `not-run` until that receipt exists.

## Procedure

1. Create a collision-free `compiled-assessment/<app-slug>/<run-id>/` directory
   with safe path segments. Do not overwrite prior runs or source inputs.
2. Write records matching the schema, with unknown metadata null, explicit
   limitations, unique collection IDs and locatable evidence. Never copy secrets.
   Use `in-progress` while writing and finalise only after checking results.
3. Keep `inputCoverage` per assessment input separate from consolidated `coverage`.
   Use all six dimensions for every inventoried component/language. An input with
   no findings still needs coverage rows. Explain scope/exclusions and sampling.
4. Persist every review record, including resolved decisions. Use the
   [review template](./assets/to-be-reviewed.template.md) only for outstanding
   technical issues. Accepted/rejected suggestions remain unresolved until
   evidence settles the issue. Only `resolved` items leave the outstanding list.
   A resolved item requires resolution evidence.
5. Use the [brief template](./assets/assessment-brief.template.json) to prepare
   `assessment-brief.json`. Draft briefs must have null confirmation. User approval
   must identify the exact brief version, package, revisions, target descriptions,
   constraints, priorities and rubric. Record confirmation provenance; do not
   infer consent. A change to approved content invalidates confirmation and requires
   a new brief. Confirm in a separate new run directory, preserving the draft.
6. Compute the brief's content digest with the read-only command below. The
   canonical payload excludes `status` and `confirmation`; it includes all other
   fields, with sorted JSON keys, compact separators and UTF-8 encoding. Record
   this digest only alongside genuine user confirmation. The digest detects
   content changes, not genuine consent; do not ask a model to guess a hash.
7. The Architect reads that confirmed brief before analysis and references its
   ID/path in the output. Use explicit `componentDispositions`, not a single label
   for hybrid options. Inherited evidence/finding/review IDs use
   `<input-run-id>::<id>`; local IDs must not contain `::`. Source/component IDs
   remain as defined by the explicitly referenced input package.
8. Write `successCriteria` as measurable proposed outcomes, not passing test results.
   Baseline is null when unknown. A confirmed criterion requires explicit provenance;
   approving target alternatives alone does not approve every proposed threshold.
   Keep criteria empty only with an explicit package limitation explaining why no
   defensible criteria can be proposed. Never invent numeric thresholds.
9. Generate Markdown and offline HTML through the options presentation skill.
   `assessmentHtml` is required for architectural assessments. Keep the local JSON
   contract distinct from upstream Unified `report.json`; no Microsoft UI compatibility
   is implied. Do not copy or overwrite upstream templates, reports or verification.
10. Validate using the procedure below. Publish actual checks and limitations, never
   claim semantic/security correctness from schema validity alone.
11. Record AI consumption in an `ai-usage.json` ledger using the
   [usage template](./assets/ai-usage.template.json) (`packageType: ai-usage-ledger`).
   Assessment agents normally lack a usage tool, so the orchestrating session captures
   per-model calls, tokens and AI credits for each contributing session after the run
   (for example from the Copilot session store, where AI credits are
   `total_nano_aiu / 1e9`). Mark unavailable sessions `not-recorded` with a reason and
   snapshots of still-running sessions `in-progress`; never estimate missing usage or
   convert credits to currency. Ledgers are additive records in their own run
   directory and never edit prior runs.

## Validation

From this skill directory, an authorised user/tool may run:

```powershell
python .\scripts\validate.py .\path\to\evidence.json
python .\scripts\validate.py .\path\to\assessment-brief.json --brief-digest
python .\scripts\validate.py .\path\to\assessment-brief.json --evidence .\path\to\evidence.json
python .\scripts\validate.py .\path\to\assessment.json --evidence .\path\to\evidence.json --brief .\path\to\assessment-brief.json --workspace C:\path\to\workspace
python .\scripts\validate.py .\path\to\evidence.json --workspace C:\path\to\workspace --receipt .\path\to\run\validation-receipt.json
python .\scripts\validate.py .\path\to\run\validation-receipt.json --workspace C:\path\to\workspace
python .\scripts\validate.py .\path\to\ai-usage.json
python .\scripts\validate.py .\path\to\scorecard.json --workspace C:\path\to\workspace
python -m unittest discover -s .\tests -p "test_*.py"
```

`--receipt` (requires `--workspace`) writes a `validation-receipt` record
(`$defs/receipt`) after validation, whether it passed or failed. It records only
workspace-relative paths (never a personal absolute path), the workspace commit
and whether tracked files were uncommitted, SHA-256 of the validator, artifact,
explicit inputs, every package input declared in report/scorecard metadata, and
every existing package artifact, the exact relative
arguments, checks performed, errors and limitations. It never overwrites an
existing receipt. Validating a receipt with `--workspace` re-hashes every
recorded file and fails if any changed. Hand-written receipts are not
contract-conformant; regenerate them with the validator.

`ai-usage-ledger` checks:
* per-session and ledger totals;
* reasons for unrecorded sessions;
* the absence of price fields.

`executive-scorecard` checks that:
* every rubric dimension appears exactly once;
* weak/not-assessed ratings carry a next action and block `ready`;
* `processStage` is valid;
* the optional `practiceAlignment` block (best-practice alignment) has each
  `BP-*` dimension exactly once, cites only declared frameworks, cites every
  declared framework, gives a next action when today's rating is `not-aligned`
  or `not-assessed`, and has no target ratings without a named option and an
  options assessment input;
* with `--workspace`, inputs and artifacts exist and the presentation's HTML
  sections are present.

`plan-on-a-page` checks for unique phase and agency-input IDs, and rejects dates,
durations, FTE or currency in the objective, phases and entry criteria.

`application-assessment-report` requires `--plan` and checks that:
* the effort band matches the points under the provisional band table, or is
  `withheld`;
* effort text contains no time or money;
* every `inferred-agency-to-confirm` item links to an existing agency input;
* report and plan agree on application, run, pathway, band and risk IDs;
* scorecard input references match the report's shared declared inputs;
* unrecorded AI usage is disclosed;
* the optional plain-language layer stays short: each `glance` item and each
  per-section `inShort` sentence has at most 30 words, every `inShort` value is
  exactly one sentence, and the average sentence length across them is at most
  20 words;
* optional `diagrams` hold at most one `current` and one `target` interactive
  diagram with workspace-relative paths;
* with `--workspace`, inputs exist, the ten report sections are present in the
  HTML, and each diagram's spec and HTML exist, match their recorded SHA-256 and
  load nothing from the network.

Offline report and plan HTML may contain static inline `<svg>` charts (drawing
elements only: `svg`, `g`, `path`, `rect`, `circle`, `ellipse`, `line`, `polyline`,
`polygon`, `text`, `tspan`, `title`, `desc`) and `<details>`/`<summary>`. Scripts,
`foreignObject`, images, `use`, animation, event handlers, `href`/`xlink:href`
inside SVG, external links other than reviewed `https` URLs, and CSS `url()` or
`@import` stay forbidden. Interactive diagram pages are separate files and are
never embedded in the report.

```powershell
python .\scripts\validate.py .\path\to\plan-on-a-page.json --workspace C:\path\to\workspace
python .\scripts\validate.py .\path\to\assessment-report.json --plan .\path\to\plan-on-a-page.json --workspace C:\path\to\workspace
```

python -m unittest discover -s .\tests -p "test_*.py"
```

Paths in artifact fields are workspace-relative. The validator accepts explicit
input paths rather than automatically following paths supplied by reports.
`--workspace` additionally checks artifact existence and exact referenced-package/
brief paths within that workspace. Without it, output states that disk-artifact
checks were not performed. Missing dependencies/configuration return exit 2;
invalid packages return exit 1; unreadable/malformed JSON returns exit 2;
successful performed checks return exit 0.

The script checks structure, references, dimension coverage, source/brief identity,
review carry-forward, component disposition completeness, success-criterion
references and points arithmetic. With `--workspace`, it also checks required HTML
sections, unresolved placeholders and active-content restrictions.
It does not prove source equivalence, genuine consent, non-overlapping work,
claim truth, full scan coverage or Markdown/JSON semantic agreement.
Review these manually and record sampling/reasons.

Agents without an execution tool must not invoke terminal commands or expand
permissions. Perform and disclose manual checks, then request external validation
when needed. Automated validation remains `not-run`, not passed. A final package
may be completed-with-review while validation limitations remain explicit.

## Shared records and lifecycle

Read `$defs` in the schema for authoritative shapes. Final packages are
`completed` when no unresolved reviews remain and `completed-with-review`
otherwise. This is completion of analysis, not assurance. In-progress packages
are never valid Architect inputs.

Use the [synthetic fixtures](./tests/fixtures.py) and
[negative/positive tests](./tests/test_validate.py) as executable examples.
They include fabricated technologies/claims for validation, not real assessment
findings. Empty arrays are explicit; unknown is not zero.

## Troubleshooting

* Unsupported 1.0/1.1 packages need explicit migration, not a version-field edit.
* Missing schema fields/references require correction, not disabling validation.
* Source revision/confirmation mismatch requires new evidence or a newly confirmed
  brief; user acknowledgement alone is not source-equivalence proof.
* An inability to run the validator is a disclosed validation limitation, not
  permission to install tools or launch application code.
* A receipt hash mismatch means the package changed after validation; re-validate
  into a new receipt rather than editing the old one.

> Brought to you by LegacyAppMod/Shared
