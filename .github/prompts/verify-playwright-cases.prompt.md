---
name: verify-playwright-cases
description: 'Replay approved Playwright cases on the rewritten application with full-page screenshots at eligible checkpoints.'
agent: 'Playwright Test Agent'
argument-hint: 'devUrl=... features=... [personas=...]'
---

# Verify Playwright Cases

## Inputs

* `devUrl`: Confirmed non-production HTTPS URL for the rewritten application.
* `features`: Feature IDs, named workflows, or `all`.
* `personas`: Application-specific persona IDs or names, or `all`. When omitted,
  use documented personas relevant to the selected features. Resolve their roles,
  permissions and access context from the approved assessment and current request;
  do not infer access from persona names or invent missing mappings.

## Requirements

Use [replay mode](../agents/playwright-test.agent.md#replay-only) with
`screenshots=each-page`. Resolve the approved assessment and suite from the
[coverage index](../../playwright-test/coverage.yaml); report ambiguous matches rather
than choosing a baseline. Match cases to the selected personas and mapped access
contexts; historical audience labels do not establish persona coverage without
an approved mapping. Resolve the deployed build from trusted metadata or a
user-confirmed identifier. Run existing approved cases with fresh evidence, report
discrepancies, and mark cases with no compatible spec or driver as blocked. Do not
discover or rewrite cases, change assertions, or reuse prior results as a new pass.

Capture a fresh full-page screenshot at every eligible page or workflow step and after
each distinct tested state change. Attach the numbered screenshots to the HTML report
and record any skipped checkpoints and reasons in the test report. Never capture
sign-in, MFA, or card-entry pages.

For a scoped request, use `auth=interactive` so the user can sign in once before the
first eligible authenticated case. Keep `features=all` unattended. Follow the agent's
preflight and evidence safeguards; this prompt does not approve data changes.