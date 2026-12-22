# Files and batch processing

## Applies when

Select this pattern when the slice uploads/downloads documents, imports or
exports records, produces reports or processes work in batches. Combine
persistence, rule, calculation, UI and integration patterns where they affect
the processing or delivery outcome.

## Discover

- Trace each file/document kind and processing entry point separately, including
  non-UI imports, exports and scheduled jobs. Record accepted formats, encoding,
  field layout, record selection, ordering and limits where relevant.
- For document flows, trace file count, storage, readback and delivery, plus
  applicable upload, removal, save/resume, review and submission behavior.
- Record malformed, empty, duplicate and oversized input behavior where the
  source distinguishes it. Identify validation rules, rejection reasons and
  whether processing stops or continues.
- Trace batch boundaries, checkpoints, partial commits, cancellation,
  interruption, restart and retries. Identify which records are repeated,
  skipped, rolled back or reported after recovery.
- For reports/exports, trace selection rules, grouping, totals, formatting,
  locale/time zone and delivery. Distinguish report content from its template
  and trace any dynamic content to authorized source evidence.
- Record approved conversion mappings, representative files/data and expected
  reconciliation results. Do not infer accepted input or content from the rewrite.

## Verify

- Assert accepted/rejected file and record outcomes for each behaviorally
  distinct kind, format and condition. Verify evidenced count/size limits,
  storage/readback and download/delivery behavior.
- Name tests for each document kind's applicable upload, removal, save/resume,
  review and submission outcomes; a single upload test does not cover the lifecycle.
- Exercise partial failure, interruption and restart at relevant boundaries.
  Assert the evidenced state of completed, pending and rejected work, including
  duplicate effects or prevention only as established by source or approval.
- Reconcile processed/rejected counts and totals where part of the contract.
  Verify error reports identify the required record, reason and outcome.
- Assert report/export selection, ordering, complete content and required
  format compatibility. Verify totals and temporal selection with the relevant
  patterns; approved format changes require decision-backed expectations.
- Verify observable outputs and downstream delivery in the intended authorized
  environment, not only that a parser, renderer or mocked upload returned success.

## Evidence limits

A parser unit test does not establish whole-batch recovery, persisted state
or external delivery. A generated file's existence does not prove its contents
or consumer compatibility. Small fixtures establish only their recorded cases;
throughput or maximum-volume claims need separately applicable evidence.
Use approved isolated data and storage, and keep inaccessible formats, historical
fixtures, production-only dependencies and unexecuted lifecycle checks explicit.

## Examples

Instantiate source-backed cases such as:

| Case | Outcome to establish from source |
| --- | --- |
| A malformed record appears after valid records | Stop/continue behavior, persisted state and rejection report |
| Processing stops after an evidenced commit/checkpoint | Restart position and repeated or skipped effects |
| A saved document is removed before submission | Stored/read-back state and final delivery |
| An export contains nulls, separators or multiple locales | Required escaping, encoding, layout and content |
| A report spans a date boundary | Selected records and displayed/exported totals |

These are discovery prompts, not assumed processing, rollback or output guarantees.
