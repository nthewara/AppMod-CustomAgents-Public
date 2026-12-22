---
name: discover-playwright-cases
description: 'Draft assessment-based cases, then explore legacy dev for more cases and full-page evidence.'
agent: 'Playwright Test Agent'
argument-hint: 'legacyUrl=... features=... [personas=...] [assessment=assessment] [rewrite=true]'
---

# Discover Playwright Cases

## Inputs

* `legacyUrl`: Confirmed non-production HTTPS URL for live discovery.
* `features`: Feature IDs, named workflows, or `all`.
* `personas`: Application-specific persona IDs or names, or `all`. When omitted,
  use documented personas relevant to the selected features. Resolve their roles,
  permissions and access context from the approved assessment and current request;
  do not infer access from persona names or invent missing mappings.
* `assessment`: Approved assessment path; defaults to `assessment`.
* `rewrite`: Set to `true` to revise selected case definitions in place, preserving their IDs and historical evidence.

## Requirements

Use [Phase 1](../agents/playwright-test.agent.md#phase-1-plan-assessment-coverage) with
`discovery=live` and `screenshots=each-page`. Draft or reuse assessment-based cases
first, then explore as many distinct authorised scenarios as possible on legacy dev
within the selected feature and persona scope.
Capture eligible full-page checkpoints and link them in the matrix. Keep new observations
separate from approved expectations. Stop at the matrix and discovery evidence: do not
generate specs, use `legacyUrl` as `devUrl`, or run regression tests.

For a scoped request, use `auth=interactive` so the user can sign in once before the
first eligible authenticated step. Keep `features=all` unattended. Follow the agent's
preflight and evidence safeguards; this prompt does not approve data changes.