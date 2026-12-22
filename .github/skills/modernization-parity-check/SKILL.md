---
name: modernization-parity-check
description: "Maintain legacy-to-modern traceability and evidence-driven verification for the accepted target. Select behaviour patterns, seed/update matrices and run coverage/sign-off gates; report engineering compliance separately. Not for source extraction or feature implementation."
---

# Modernization parity check

The safety net for the program. It cross-checks the AI's modernization output
against controlling legacy code so nothing is silently dropped or changed
without approval. The assessment indexes evidence and tracks inventory coverage.
Two mechanisms are required:

1. **Traceability matrix** — every `FEAT/ENT/DO/BR/INT` ID mapped to a modern
   artifact, a track, a status, and a named parity test. Markdown for review,
   YAML/JSON as the source of truth for recorded traceability and status.
2. **Automated parity tests** — executable checks that the modern behavior
   matches expectations derived from controlling legacy code and its consumed
   inputs, or explicitly approved differences. No item is `Verified` without one.

Read the caller's shared modernization conventions for the ID scheme and status
lifecycle. Locate the selected assessment root and accepted target decisions.
Choose test tooling through compatible migration guidance and repository
conventions; this skill's examples do not select a technology stack.

## Behavioral source of truth

Controlling legacy code defines behavior, not assessment prose or registry
descriptions. Trace the actual execution paths and the data, configuration or
resources they consume. Treat those inputs as authoritative only where the code
uses them for the relevant behavior or content, obtaining authorized evidence
of their values where needed.

Use the assessment to locate evidence and track coverage. Verify documented
expectations against the controlling code before using them as a test oracle.
If assessment claims disagree with code, use the code-derived expectation for
like-for-like behavior and record the discrepancy as an assessment gap.
Reconcile catalogue records when authorized; do not change the rule or assertion
merely to match the assessment. Only a recorded application-specific approval
authorizes an intentional difference.

If the controlling path or required consumed inputs cannot be established, or
a conflict with accepted requirements remains unresolved, block affected work.
Do not substitute documented behavior for missing code or runtime evidence.

## When to use

- Right after `legacy-code-assessment`, to **seed** the matrix (all `NotStarted`).
- Before implementing or comparing a selected slice, to select verification
  patterns and prepare a source-backed checklist.
- During modernization, to **advance** status and attach modern artifacts/tests.
- On demand, to run the **coverage gate** and the **completeness gate**.
- At the end, to produce the **parity sign-off report**.

## Traceability matrix

Source of truth for recorded traceability and status: the selected assessment
root's `parity/parity-matrix.yaml`
(schema in [parity-matrix.schema.json](schemas/parity-matrix.schema.json)).
Its Markdown mirror is `parity/parity-matrix.md` under the same root.

Each entry:

| Field | Meaning |
|---|---|
| `id` | the assessed item ID (`FEAT-001`, `ENT-003`, …) |
| `type` | feature / entity / data_object / business_rule / integration |
| `name` | human label (copied from the registry) |
| `legacy_source` | legacy file path(s) the item came from |
| `modern_artifact` | path(s) to the modern code that implements it (empty until built) |
| `track` | `code` \| `azure` \| `shared` |
| `status` | `NotStarted` \| `InProgress` \| `Implemented` \| `Verified` |
| `parity_test` | `workspace/relative/test-file::test-name` (required for `Verified`) |
| `notes` | deltas, intentional behavior changes, risks |

## Parity test strategy

Use catalogue types to locate evidence and choose test purposes, then specialise
the checks by observed behavior. Select tooling compatible with the accepted
target and existing repository. Framework and provider examples are conditional,
not requirements for every target.

| Item type | Parity test | Tooling |
|---|---|---|
| `feature` (UI/flow) | Browser flow asserting the code-derived scenario, validation, access and failures | Compatible browser runner; Playwright supports Angular and React |
| `feature` (API/endpoint) | Integration test of observable contract and side effects | Target API runner; xUnit + WebApplicationFactory for a .NET API |
| `feature` (batch/event/file) | Processing outcomes, rejected inputs, partial completion and recovery | Compatible job, message or file-processing test harness |
| `business_rule` | Decisions, validation, transitions, calculations and other source-backed outcomes | Selected language's unit/integration runner |
| `data_object` | Contract shape, formats and nullability, including approved cross-language mappings | Schema/serialization assertions in a compatible runner |
| `entity` | Model plus persisted data/query/constraint behavior under approved mappings | Representative target data store and conversion checks |
| `integration` | Payload, access, outcome, retries/idempotency and partial-failure contracts | Contract tests plus approved sandbox/deployed checks where required |

## Selecting and applying verification patterns

1. Use the selected features and associated `BR/ENT/DO/INT` records as an evidence
   index. Trace actual legacy entry points, inputs, conditions and observable
   outcomes, including non-UI paths. Flag source-backed catalogue omissions and
   contradictions; do not constrain discovery to existing records or the rewrite.
2. Consult the [pattern index](reference/parity-test-patterns.md) and load only
   references triggered by that evidence. A feature may need several patterns.
   Record each selection's applicability reason; an application label or catalogue
   type alone is not enough. Establish expectations before comparing the target.
3. Instantiate every applicable obligation as a source-cited checklist item.
   Record its associated catalogue IDs, legacy state/inputs, expected outcome or
   approved difference, target location, planned verification and disposition.
   Include each behaviorally distinct condition and failure/recovery outcome.
   Use local check identifiers such as `CHK-001`, not new legacy registry IDs.
4. Maintain the checklist in the selected root's `parity/parity-tests.md` using
   the [report template](templates/parity-tests.md), or reuse an authorized slice
   checklist and link it from that report. Update it during planning, execution
   and checkpoints, not only at sign-off. One record may need several checks;
   a shared test supports several checks or IDs only through explicit assertions.
5. Derive additional application-specific checks where no pattern fits. A missing
   or unmatched optional pattern is a guidance gap, not permission to omit
   behavior or an automatic implementation blocker. Disclose the limitation and
   derive checks only when controlling evidence and a suitable method are
   established. Record unresolved expectations, access or approvals as blocks.
   Justify non-applicability or scope exclusions with evidence; do not use them
   to relabel a failed or unexecuted required check.
6. Execute and reconcile every required check before `Verified`. Record named
   assertions, results, exercised/mocked layers, environment, revision and runner
   evidence. Reconcile both missing legacy outcomes and unapproved new outcomes.
   A selected pattern or passing item-level locator is not evidence for unchecked
   behavior. Reassess applicability and rerun affected checks after relevant changes.

Patterns supply questions and techniques, not business expectations, target
technologies or permission to improve legacy behavior. Use controlling source
and approved decisions for the answers. Record target engineering requirements
separately; their verification does not substitute for legacy parity.

## Test authoring

Test naming: `Parity_<ID>_<shortname>` (e.g. `Parity_BR_014_StatusTransition`).
The `parity_test` field stores the workspace-relative test file and name as
`tests/path/to/file::Parity_<ID>_<shortname>`.

Authoring rules:
- Use the registry to locate and trace evidence. Derive expected results from
  the controlling legacy path and the inputs it consumes, or from a recorded
  approved difference. Do not copy expected values from the rewrite. Flag
  registry omissions and contradictions rather than treating missing coverage
  as a pass.
- Map each distinct in-scope outcome to a named assertion or an explicit gap.
  A shared test may cover several outcomes, but its name or pass result alone
  does not establish that it asserted them.
- Put the parity name in an actual discoverable method or test title, not only
  a comment. Store the exact runner test name in the locator.
- For workflow rules, assert every legal and illegal transition in the selected
  scope.
- For authorization rules, assert each role's allowed/denied access.
- Record approved intentional behavior changes and their approval evidence in `notes`, and add a test for the *new*
  intended behavior — do not silently weaken the assertion.
- Validate approved data/contract transformations instead of requiring identical
  physical types across platforms. Expected mappings come from approved decisions,
  not from introspecting the new implementation.
- Substitute data stores do not establish parity for provider-specific behavior.
  Use the persistence pattern for representative-store and conversion evidence.
- A successful mocked call does not verify a live integration. Check observable
  outcomes and error/partial-failure behavior, and disclose sandbox/runtime gaps.
- Keep target architecture, security, UI, quality and delivery evidence separate
  from legacy parity. Their requirement IDs are not legacy inventory entries.

## Status evidence

Reconcile recorded files against disk before new progress. `Implemented` requires
actual artifacts and passing applicable build/type-check commands and mandatory
quality gates. `Verified` requires the named test to exist and pass in a real run
at the tested revision, plus passing evidence for every required checklist item
associated with that record. Failed, skipped or unexecuted checks do not establish
verification. Record blocks and clear unsupported evidence instead of advancing
status to complete a report.

## Gates

### Coverage gate (run early and often)

Fails if any registry ID is absent from the matrix, or any matrix entry
references a non-existent ID. Checks the mapping to the assessment; it cannot
detect behavior omitted from the registry. Reconcile the selected scope
against the legacy entry points and outcomes separately.

### Completeness / sign-off gate (run at the end)

Fails unless all five behavior registries are present (including explicit empty
registries), every parity entry is `Verified`, and every enumerated source is
accounted for by a mapped ID or a reasoned out-of-scope decision. Each declared
population must have exactly its declared number of ledger entries, including
explicit zero-count populations.

Every `Verified` entry must name a test as
`workspace/relative/test-file::test-name`. Supply
`parity/parity-test-results.json` with the executed source commit, the parity
matrix SHA-256, and one passed result per Verified entry, including each test
file's SHA-256. The checker requires a clean tracked/untracked workspace other
than that receipt, and verifies the matrix and test-file hashes. The receipt
commit must be `HEAD`, or an ancestor of `HEAD` with no intervening changes
other than committing the receipt itself. This lets the receipt be persisted
without invalidating the source revision it records. The checker does not
execute tests or prove that a receipt's runner claim is genuine; generate the
receipt from a trusted test runner and retain its CI run link/log as independent
evidence.

The receipt shape is defined in
[`schemas/parity-test-results.schema.json`](./schemas/parity-test-results.schema.json).
For each `tests` row, `id` and `parityTest` must match the matrix, `result` must
be `passed`, and `testFileSha256` is the SHA-256 of the named test file. Set
`matrixSha256` to the SHA-256 of the exact `parity-matrix.yaml` used for the run,
and `commit` to its clean workspace `HEAD`.

The matrix's single `parity_test` locator and matching receipt remain item-level
evidence. Keep additional checklist test results in trusted runner output and
link them from the checklist. Do not add checklist fields or extra per-check
rows to the existing receipt format. The checker does not read this checklist,
select patterns or prove assertion coverage. Reconcile required checks separately
before advancing status or claiming sign-off; a checker pass alone is insufficient.

## Procedure

1. Seed: read the selected assessment root's `registry/*.yaml`; create one matrix entry per ID
   at `NotStarted`, copying name/source and setting `track` (entities/business
   rules/data objects/features default `code`; integrations use their registry
   `track`; auth is `shared`). Run the coverage gate.
2. Prepare: follow pattern selection and instantiate the selected slice's
   source-backed checklist before dependent implementation or comparison.
3. Update: when a modernization agent reports a built artifact, confirm its
   on-disk evidence, set `modern_artifact`, advance status, and (if a test exists)
   set `parity_test`. Retain partial scope and checklist gaps.
4. Verify: only flip to `Verified` after the named parity test and every required
   associated check pass. Never infer `Verified` from "code looks done". Record
   the item-level result, commit, matrix hash and test-file hash in the receipt;
   retain the additional checklist evidence separately.
5. Report: regenerate `parity-matrix.md` from YAML and maintain `parity-tests.md`;
   finalise its verdicts and gate result on sign-off. Report accepted engineering
   requirements separately, including applicability, method, result, evidence
   and revision. The checker does not evaluate these requirements or grant
   application acceptance; unresolved requirements and approvals remain explicit.

## Resources

- [Matrix template](templates/parity-matrix.md).
- [Checklist and sign-off report template](templates/parity-tests.md).
- [Matrix schema](schemas/parity-matrix.schema.json).
- [Verification pattern index](reference/parity-test-patterns.md).

Load the following references only when applicable:

- [UI content and interaction](reference/verification-patterns/ui-content-interaction.md).
- [Business rules and validation](reference/verification-patterns/business-rules-validation.md).
- [Calculations and temporal rules](reference/verification-patterns/calculations-temporal.md).
- [Persistence and concurrency](reference/verification-patterns/persistence-concurrency.md).
- [Integrations and messaging](reference/verification-patterns/integrations-messaging.md).
- [Files and batch processing](reference/verification-patterns/files-batch.md).
