# UI content and interaction

## Applies when

Select this pattern when the authorized slice renders screens, consumes content
resources, exposes conditional controls or supports user navigation. Combine it
with business-rule, persistence, integration or file checks where those paths
affect the user-visible outcome.

## Discover

- Inventory the legacy first, before opening the equivalent modern screen.
  Follow view routes and recursively resolve nested templates, includes and
  components using their actual parameters, locale and role conditions.
- Read the message sources, client/server handlers and validators that control
  what is shown, accepted and saved. A wrapper, label or screenshot alone does
  not establish behavior.
- Follow content lookups to the exact record, resource or template consumed by
  the runtime, including database-managed information pages. Capture the complete
  rendered copy, source key, locale and applicable state from authorized read-only
  evidence. A template that only binds a value is not evidence of its content.
- Record one source-cited check per field, text item and action in each in-scope
  screen and role-dependent state, including items absent from the rewrite.
  Capture headings, paragraphs, lists, warnings, citations, navigation, labels,
  options, defaults, visibility, enabled/required conditions, limits, counters,
  help, links, and validation, error and confirmation messages.
- Record the page heading, step heading and each breadcrumb independently.
  For shared headers, cite both the rendering template and each route/state's
  supplied value, including stage-specific suffixes verbatim.
- Trace editable fields and actions through client/server rules, persistence,
  external effects and success/failure outcomes. Identify what permits or blocks
  navigation, save, resume, removal, review and submission where applicable.

## Verify

- Reconcile every check against rendered screens for each applicable state.
  Assert full visible copy, order and link destinations against the source-backed
  baseline or an explicitly approved difference. Styling changes do not approve
  content changes.
- Use exact-text assertions for page headings, step headings and breadcrumbs,
  including each distinct value supplied to a shared header. A passing
  step-heading assertion does not verify the page heading or breadcrumb.
- Exercise each behaviorally distinct visibility, enabled/disabled and required
  condition, field-specific error and action outcome. Verify both permitted
  and rejected progression, not only that navigation reaches a screen.
- Assert saved/resumed state and the observable outcome of each action through
  its relevant runtime boundaries. Use the file pattern for each document kind's
  applicable upload, removal, review and submission checks.
- Treat missing, hidden or disabled in-scope controls as gaps unless a difference
  is approved. A warning is not a substitute for a working action. Record
  inaccessible content and conflicts with rules or accepted requirements as blocks;
  do not paraphrase copy or change a rule to conceal the conflict.

## Evidence limits

A passing heading, screenshot or navigation test alone does not establish
content or action parity. A mocked browser flow verifies only the UI layers it
exercises, not persistence or external delivery. Record replaced layers and keep
unsupported claims unverified. Use isolated test data and approved authentication;
do not perform side-effecting comparisons against legacy production without approval.

## Examples

Conditional TypeScript/Playwright fragment for a browser target:

```typescript
test('Parity_FEAT_001_SubmitRecord', async ({ page }) => {
  await page.goto('/records/new');
  await page.getByLabel('Reference').fill('approved-fixture-reference');
  await page.getByRole('button', { name: 'Submit' }).click();
  await expect(page.getByRole('status')).toHaveText('Submitted');
  await page.reload();
  await expect(page.getByRole('status')).toHaveText('Submitted');
});
```

The route, labels, fixture and result are fabricated. Adapt them to evidenced
behavior and compatible fixtures; this fragment is not a complete checklist.
Add independent heading, breadcrumb, full-content, validation and rejected-path
assertions where applicable. A mocked backend cannot prove the reload persisted data.
