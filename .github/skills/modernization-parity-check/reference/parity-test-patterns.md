# Parity test patterns

Select verification patterns from behavior established by controlling legacy
code in the authorized slice, not from an application label or a preferred
stack. Use catalogue records as an index, then trace the actual code paths and
the inputs, configuration and resources they consume. The patterns overlap
and are not an exhaustive taxonomy of applications.

Catalogue descriptions are claims to verify against code, not behavioral
authority. Record discrepancies as assessment gaps and preserve code-defined
behavior unless a recorded application-specific decision approves a difference.
Missing controlling evidence is a block, not permission to use assessment prose
as the expected answer.

## Selection index

| Pattern | Evidence that triggers selection |
| --- | --- |
| [UI content and interaction](verification-patterns/ui-content-interaction.md) | Rendered screens, conditional controls, content resources and navigation |
| [Business rules and validation](verification-patterns/business-rules-validation.md) | Decisions, eligibility, classification, permissions, constraints or workflow transitions |
| [Calculations and temporal rules](verification-patterns/calculations-temporal.md) | Numeric derivations, reference-data selection, effective dates, expiry or scheduling |
| [Persistence and concurrency](verification-patterns/persistence-concurrency.md) | Stored state, queries, constraints, transactions, competing updates or data conversion |
| [Integrations and messaging](verification-patterns/integrations-messaging.md) | API/wire contracts, external effects, callbacks, retries, delivery or message ordering |
| [Files and batch processing](verification-patterns/files-batch.md) | Uploads, downloads, imports, exports, reports, partial processing or restart |

Load all relevant patterns, but not unrelated references. For example, an import
may need file/batch, persistence and business-rule checks. A stateless API does
not acquire database or UI obligations merely because they appear in this index.
If a search, streaming or other behavior is not covered, derive application-specific
checks from source and record them in the same checklist.

Record the applicability reason for each selection. Apply a pattern's individual
checks only where the behavior is evidenced or an accepted requirement makes
them relevant. Record scope exclusions and non-applicability with their basis.
Do not treat missing source, credentials, or failed execution as non-applicability.
A missing optional pattern does not remove the obligation to verify the behavior.

## Pattern structure

Each reference uses the same sections:

- Applies when: source-backed conditions that trigger its use.
- Discover: questions to answer from controlling source, inputs and state.
- Verify: outcomes and relevant edge cases to instantiate as checks.
- Evidence limits: claims that mocks or substitute environments cannot prove.
- Examples: illustrative techniques, not extracted application facts.

Patterns provide questions and verification techniques, not the application's
expected answers. They must not mandate a provider, framework, stronger delivery
guarantee, changed business rule or content redesign. Preserve the evidenced
behavior unless a recorded application-specific decision approves a difference.
Surface conflicts with accepted requirements rather than silently resolving them.

## Instantiating checks

Follow the [parity skill](../SKILL.md#selecting-and-applying-verification-patterns)
to record source-cited checks in the existing report or linked slice checklist.
Keep source/state, expected outcome or approved difference, target location,
test method, result and gaps together. Group cases only when the controlling
rule and observable outcomes are equivalent.

Choose runners compatible with the accepted target and existing repository.
Code fragments in the references are conditional examples, not standalone tests.
Adapt fabricated roles, routes, records and fixture helpers to actual evidence.
Do not generate expected values from the modern implementation.

Put each parity name in an actual discoverable method or test title. A comment
containing an ID does not verify that item. Record the exact test file and runner
name as `workspace-relative-file::test-name`. For parameterized tests, retain the
discoverable case names or supported runner selection and evidence for every
required case. A test's name or aggregate pass does not prove unchecked outcomes.

## Evidence and engineering requirements

Use the existing matrix and test-results receipt format regardless of runner.
Record real test results and retain trusted CI logs. The integrity checker checks
structure and hashes; it neither reads the verification checklist nor proves
assertion coverage or genuine execution. Reconcile all required checks separately.

Record architecture, accessibility, security, performance and delivery checks
under accepted engineering requirement IDs separately from the legacy inventory.
Both sets of evidence are required where applicable; neither implies the other.
