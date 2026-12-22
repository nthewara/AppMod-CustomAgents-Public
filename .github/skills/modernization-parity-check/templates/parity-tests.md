# Parity sign-off report — {{APP_NAME}}

> Maintain the verification checklist during selected feature slices and
> finalise the report when the completeness gate is run. Unexecuted checks
> remain explicit; do not infer a passing verdict from a partial run.

**Generated:** {{DATE}}
**Legacy parity verdict:** _PASS / FAIL / UNVERIFIED_
**Accepted target requirements:** _PASS / FAIL / UNVERIFIED_
**Overall application acceptance:** _NOT ASSESSED / BLOCKED / ACCEPTED_
**Target package and version:** {{PROFILE_REFERENCE}}
**Accepted data target:** {{DATA_TARGET}}

Report overall acceptance only when all applicable evidence and approvals exist.
The parity checker does not evaluate engineering compliance or authorize release.

## Completeness gate

| Check | Result |
|---|---|
| All items `Verified` | _y/n_ |
| Every enumerated source is accounted for in the coverage ledger | _y/n_ |
| Every `Verified` item has a matching passed test-results receipt | _y/n_ |
| Receipt commit, matrix hash and test-file hashes match | _y/n_ |
| Coverage gate passing (matrix ↔ registry bijection) | _y/n_ |

The automated gate validates recorded IDs, receipts and integrity. The
verification checklist below is a separate reconciliation requirement; the
checker does not evaluate its applicability decisions or assertion coverage.

## Verification checklist

Update these rows during planning, execution and checkpoints. Use local check
identifiers, not new legacy registry IDs. If an authorized slice checklist already
exists, link it here rather than duplicating its rows. Retain source-backed
omissions as gaps until their catalogue mapping is resolved.

**Selected slice and scope:** {{SLICE_SCOPE}}
**Linked slice checklist, if used:** {{CHECKLIST_REFERENCE}}
**Tested revision and working-tree state:** {{TESTED_REVISION}}

| Check | Catalogue IDs | Pattern and applicability reason | Legacy source, state and inputs | Expected outcome or approved difference | Target location and planned method | Named assertion and runner evidence | Layers, environment and revision | Disposition, result and gap |
|---|---|---|---|---|---|---|---|---|
| CHK-001 | FEAT-001 / BR-001 | selected pattern or application-specific; evidence-based reason | source citation and representative state/inputs | source-backed expectation or decision reference | mapped artifact and verification method | file::test plus case/assertion and run evidence | exercised/mocked layers, environment and revision | mapped / blocked / approved difference; passed / failed / skipped / unexecuted; remaining gap |

Record excluded paths or non-applicability with their source/scope basis. Missing
access or unexecuted required checks are gaps, not exclusions. One record may
require many checks; one test can support several checks only through explicit
assertions. Compare in both directions: omitted legacy outcomes and unapproved
new outcomes. All required checks need passing evidence before `Verified`.

## Status breakdown

| Status | Count |
|---|---|
| NotStarted | |
| InProgress | |
| Implemented | |
| Verified | |

## Non-verified items (blocking)

| ID | Type | Status | Reason | Owner track |
|---|---|---|---|---|
| — | — | — | — | — |

## Parity test run

| Parity test (`file::test`) | Item | Result | Runner evidence |
|---|---|---|---|
| tests/path/to/file::Parity_BR_001_… | BR-001 | pass/fail/skipped | CI run link |

The checker verifies receipt structure and recorded hashes; it does not execute
tests or establish that a runner claim is genuine. Retain the trusted CI run
link or log as independent evidence, including additional checklist test results.
The matrix and receipt retain one locator/result per item; do not add per-check
rows to the receipt. A passing locator alone does not cover other required checks.

## Intentional behavior changes (deltas)

> Items where modern behavior intentionally differs from legacy, with the
> approving rationale. Each must still have a test asserting the *new* behavior.

| ID | Legacy behavior | Modern behavior | Rationale and approval evidence |
|---|---|---|---|
| — | — | — | — |

## Accepted target-requirement verification

> Keep engineering IDs out of the legacy registry and parity matrix. A parity
> pass is not proof of architecture, security, accessibility or delivery compliance.
> Missing or unexecuted checks remain unverified; manual reviews are labelled.

| Requirement | Component / applicability | Method | Result | Evidence | Tested revision |
|---|---|---|---|---|---|
| — | — | automated / manual | pass/fail/unverified/not applicable with rationale | — | — |

## Remaining decisions and approvals

| Decision or gap | Dependent work | Owner | Resolution / approval evidence |
|---|---|---|---|
| — | — | — | — |

Record database conversion/recovery evidence and external-service limits where
applicable. Package acceptance, passing parity tests and deployment authorization
are separate decisions.
