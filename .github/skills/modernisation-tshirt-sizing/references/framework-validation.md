# Sizing framework validation

This is reusable framework/test documentation, not an application sizing output.
It is bundled with the skill. Source evidence generally stays in `Assessments`
(verify alternatives with the user); generated sizing runs belong in
`Assessments\sizing\<application>\<option>\<run-id>` within each repository.

## Verdict

The framework is suitable for provisional, evidence-backed relative comparison.
It is not yet a validated estimator of token totals, person-days, cost or elapsed
delivery time. No completed-project calibration data was supplied; the user
explicitly accepted uncalibrated relative sizing on 2026-10-27.

The six catalogue dimensions are appropriate evidence lenses when translated
into affected, non-overlapping delivery work. Raw counts, LOC, system age and
disposition labels are not sufficient predictors by themselves.

## Design corrections

| Proposed idea | Assessment | Implemented treatment |
|---|---|---|
| More rules/features generally add work | Sound for distinct retained behaviour and its tests | Group shared implementations; expose exceptions/workflow coupling |
| More objects/entities mean more work | Conditional on affected mappings and transformation variety | Generated/repetitive objects are grouped; relationships and data quality are separate drivers |
| Database change adds complexity | Sound, but scope-dependent | Include stored rules, provider semantics, consumers, data conversion/reconciliation and cutover once |
| More integrations add complexity | Sound when more affected boundaries need distinct adaptation, validation or coordination | Unchanged interfaces do not automatically require adapters; direct SQL consumers count too |
| Older integrations are harder | Not defensible as a blanket assumption | Investigate unsupported protocols, testability, ownership, coupling and documentation; otherwise mark unknown |
| A more ambitious R means more effort | Useful context, not a universal ordering | Derive the component gap and change depth; apply no label multiplier |
| LOC predicts effort | Weak alone | Retain LOC as scope/provenance context, not a points/token multiplier |
| More/severe findings mean more effort | Finding count and severity are poor direct proxies | Estimate distinct remediation and assurance actions; keep urgency separate |
| Token usage plus human effort yields one numeric total | Incompatible currencies without calibration | Separate relative indices; delivery band uses the larger, not their sum |

Microsoft's cited article lists Rehost, Replatform, Refactor, Rebuild, Retire and
Retain. The programme separately adds Re-architect. The skill preserves that
distinction and mixed component dispositions.

## Executed checks

Validation date: 2026-10-27. Runtime: Python 3.14.6. Standard library only;
no dependency installations.

Run the focused suite from the workspace:

```powershell
python -m unittest discover -s .github\skills\modernisation-tshirt-sizing\tests -p "test_*.py" -v
```

The [test suite](../tests/test_score.py)
covers band boundaries, intervals, separate effort axes, monotonic increments,
shared database/integration impact tags, grouped catalogue items, disposition and
depth independence, uncertainty/confirmation gates, confidence, no-work Retain,
outsize work, input validation, evidence hashing and persistent CLI output.
The latest executed run passed all 79 tests in 2.534 seconds. Version 1.1 adds
mandatory per-component registry reconciliation, missing/new item detection,
database work mapping, reverse links, unknown/no-change handling and shared-work
checks. Existing strategy, effort, uncertainty, persistence and input-fallback
reference tests continue to pass.
The folder-layout correction adds coverage for evidence at a confirmed
alternative source root and workspace-escape rejection. Generated manifests and
results are restricted to the repository's `Assessments` folder, with sizing
runs placed under `Assessments\sizing`. The obsolete singular `assessment`
output folder is rejected. Existing source evidence and newly collected manual
records under the generated run can both be referenced without relocation.
Output-path regression cases cover relative and absolute `Assessments\sizing`
paths for three separate repository roots, reject obsolete singular input/output paths and
preserve the no-overwrite protection for existing assessment evidence.
Python syntax, skill frontmatter, JSON parsing, relative file links, ASCII/UTF-8,
trailing whitespace, single-newline endings and Git whitespace checks passed.
No generated Python caches were left under the new skill.
This report distinguishes executed checks from manual methodological judgement.

The ID reader also inventoried six supplied registries read-only (business rules,
entities, objects, features, integrations and dependencies). This checks inventory-format compatibility, not correctness
or completeness of the assessment against source. No real application size or
approval was inferred.

The compact output template was checked to have exactly four classification rows
with rationale underneath. Static checks covered nine sizing files and twelve
relative Markdown links. Templates contain intentional placeholders, not actual
application findings.

After relocation, all eight skill files passed scoped syntax/template/link and
text-hygiene checks. Generic input/summary templates and contract/validation
documentation are bundled in the skill. The former `Assessments\Sizing` folder
was verified empty and removed non-recursively; source application assessments
were not changed. The CLI's workspace-containment checks do not prove consent
to a source location; the skill must obtain that confirmation.

The fallback procedure was statically checked to require discovery of an
applicable target-state folder under `Assessments`, a user question when no
usable target is found, and manual LOC entry when measurement is impractical.
It requires persisting provenance and retaining unknowns. This validates the
presence of instructions, not live conversational compliance; no interactive
agent execution was tested. The CLI accepts evidence references but does not
perform the skill's user interview or verify manually entered values.

## Database omission pressure test and fix

The original scorer accepted a ledger that omitted database work as long as
manual completeness gates were true. It did not reconcile the registry contents
with the work ledger. The existing additive-work tests proved arithmetic, not
discovery or inclusion.

Version 1.1 requires a `databaseReview` with an evidenced change decision and a
review of every source item in all six registries for each in-scope component.
Each item is explicitly work, unchanged, not-applicable or unknown.

| Adversarial case | Enforced outcome |
|---|---|
| Completeness gates true, but one source ID is omitted | Full size withheld; missing ID identified |
| A stored-rule item is added after the ledger was prepared | Full size withheld until the new ID is reviewed |
| Database work decision has no work-area mapping | Full size withheld; known subtotal remains visible |
| A mapping uses the wrong component, ID, evidence or lacks database impact | Explicit configuration error |
| Database-tagged area has no reverse registry link | Full size withheld |
| Database compatibility/migration declared but every decision omits work | Full size withheld |
| Database scope or an item impact is unknown | Full size withheld, Low confidence |
| One area satisfies multiple registry items and database/integration impacts | Area counted once |
| No database change, supported item decisions and rationale | No automatic points uplift |
| Old 1.0 input or unsupported registry layout | Explicit migration/export error, not silent bypass |

The registry reader inventories IDs from JSON or supported ID-first YAML rows;
it is not a general YAML parser or a SQL analyser. Unsupported layouts require
an explicit provenance-preserving JSON export. Existing inputs must not be
silently relabelled; source assessment registries are not modified.

This closes the structural omission path, not every semantic one. A reviewer
could still misclassify a database-backed rule as unchanged or overlook a
concern inside an existing item. The skill now explicitly requires tracing
rule execution location, SQL-only objects, backfills, constraints, consumers and
all affected concerns within each item. Source/target interpretation and truthful
rationales still need review; tests cannot prove them.

## Synthetic scenario results

These are deliberately invented test fixtures, not measured application
estimates or evidence that the provisional thresholds predict real effort.

| Scenario | Expected and tested outcome |
|---|---|
| AI and human each score 8 | S, not M from incorrectly adding incompatible axes |
| AI interval 8-13, human 3-5 | S-M; single size withheld |
| AI-friendly work totals 3, human work totals 39 | L, driven by human assurance |
| Baseline 5/5 plus stored-rule translation 8/8 and reconciliation 5/13 | L rather than baseline S; Deep change |
| One area tagged database and integration | Same effort as one area tagged database; no double counting |
| Database registry decision or work mapping omitted despite true manual gates | Full classification withheld |
| Four distinct changed integrations at AI 5/human 8 each | L, Integration-led |
| One transformation references 500 catalogue objects | Same size as the same transformation referencing one; count alone adds no points |
| Several findings share one security remediation | One scored remediation, not one charge per finding |
| Small deep rebuild versus broad shallow rehost | S/Deep and XL/Shallow respectively |
| All components share one R or contain different Rs | Explicit strategy or Mixed, with distinct dispositions preserved |
| Manually supplied LOC and target recorded under Assessments | Valid evidence references without claiming automatic measurement |
| Unknown work bounds, target confirmation or source alignment | Full size withheld; known subtotal remains visible |
| Retain with no delivery work | Not-applicable, not S |
| Known effort exceeds XL anchor | Exceeds-rubric, not saturated XL |

## Checking a supplied application example

Use this manual, evidence-grounded applicability check before sizing a real
application. It is illustrative and does not assign a size to `<App>`.

An integration registry at
`Assessments/<App>-CustomAgent/registry/integrations.yaml` may describe several
integration boundaries. That does not establish the same number of integration
rewrites:

* A database persistence boundary does not imply an engine migration or a
  physical relocation while hosting, live schema and downstream consumers are
  not established.
* A preserved vendor or API contract supports compatibility testing and
  discovery. It does not establish a payload or protocol rewrite.
* A confirmed file-storage change needs file lifecycle and replay validation,
  and must not also be scored as an identical integration rewrite.
* A singleton scheduled worker needs operational validation. A change of host
  is a decision, not an automatic rewrite.
* Identity, telemetry and release assurance should not disappear from delivery
  scope just because no business feature is being rewritten.

Counts in `overview.md` are inventory context, not affected-work counts. When an
assessment says recursive LOC was not measured, its validation limitations and
unanswered operational questions remain evidence gaps; sizing does not resolve
them.

Target diagrams and portfolio alignment documents distinguish documented,
decided, recommended and open elements. Do not promote every recommended target
edge, optional UI or product-scope inclusion to approved sizing scope.
Any existing LOC measurement elsewhere needs user confirmation of its location
and provenance before use. Manual answers are recorded in the generated
`Assessments\sizing` run, not mixed with generic skill assets.

A real run needs an agreed option, an affected-work ledger, source-aligned LOC
evidence at the confirmed source location and acceptance of the actual rubric.
Producing a plausible-looking S/M/L/XL, token total or person-day figure from
boundary counts alone would fail the framework's evidence gate.

## Remaining validation needs

* Semantic non-overlap and completeness need human/source review. Registry-ID
  coverage, ledger links and arithmetic cannot prove either or validate an
  asserted no-change rationale.
* Fibonacci-style anchors, aggregate bands, the larger-axis rule and the
  archetype majority threshold are explicit provisional policies, not empirical
  constants. Decomposition differences can change totals.
* Evidence hashes identify files. They do not prove source revision equivalence,
  genuine approval, relevant execution coverage or factual accuracy.
* Synthetic invariants do not validate an LLM's ability to extract and score
  real scopes consistently. Trial the skill on several reviewed options and
  compare independent assessors before relying on portfolio rankings.
* Collect actual model/token accounting and active human effort from completed
  comparable work. Calibrate each axis, test held-out interval coverage and
  underestimation, and version any revised rubric.

The intended use is a traceable starting point for discussion and comparison,
not a procurement commitment or a disguised delivery schedule.
