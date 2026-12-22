# Business rules and validation

## Applies when

Select this pattern when the slice makes decisions about eligibility,
classification, routing, permissions, validation or workflow transitions.
Calculations are one kind of business rule; combine the calculation pattern
when numeric or temporal behavior is present.

## Discover

- Use catalogue descriptions to locate code, not to define the rule. Trace each
  controlling legacy rule, the inputs/configuration/data it consumes and its
  callers, including non-UI entry points, client/server validation and rules
  executed by persistence or external systems.
- Derive the decision table from that code: inputs and initial state, branch
  conditions, precedence, defaults, expected outcomes and side effects.
  Identify missing, null, empty, invalid and boundary inputs where distinguished.
- Identify legal and illegal transitions, prerequisite states, duplicate actions,
  interruption/retry behavior and what retains, clears or changes stored state.
- Trace each role's access, resource ownership, cross-user boundaries and
  authentication failure paths where applicable. Distinguish UI visibility from
  the actual authorization decision.
- Cross-check catalogue claims against code and record discrepancies or omissions
  as assessment gaps. Preserve the code-defined rule unless a difference is
  explicitly approved. Do not infer inputs or precedence from assessment prose,
  labels, target code or example fixtures. Missing controlling code or required
  consumed inputs blocks the affected checks.

## Verify

- Assert each behaviorally distinct decision branch, including fall-through,
  overlapping conditions and defaults. Verify observable outcomes and side
  effects, not identical private function names or implementation order.
- Assert every legal and illegal transition in the authorized scope, with
  representative initial states and repeated actions where the source distinguishes them.
- Assert each role's allowed/denied access and relevant ownership boundaries.
  Exercise absent authentication and invalid/expired credentials where they
  affect the evidenced or approved boundary.
- Assert field and cross-field validation, relevant boundaries and errors.
  Re-assert client validation at server entry points rather than trusting the UI.
- Verify blocked decisions do not produce side effects where that is the
  expected contract, and that successful decisions produce the required effects.
  Verify partial failures and recovery through the relevant boundaries.
- Test approved changes against their decision-backed expectations separately
  from unchanged rules. Do not extend an exception to another rule, stage or environment.

## Evidence limits

A unit test of a predicate does not establish that every caller applies it or
that persistence and external effects match. Role impersonation does not prove
real identity-provider configuration. Use compatible integration checks for those
claims and retain inaccessible or unexecuted paths as explicit gaps.

## Examples

Conditional .NET/xUnit fragments:

```csharp
[Theory]
[InlineData("Created", "Submitted", true)]
[InlineData("Submitted", "Approved", true)]
[InlineData("Approved", "Created", false)]
public void Parity_BR_014_StatusTransition(string from, string to, bool allowed)
{
    Assert.Equal(allowed, _workflow.CanTransition(from, to));
}
```

```csharp
[Theory]
[InlineData("Reader", false)]
[InlineData("Reviewer", true)]
public async Task Parity_BR_022_QueueAccess(string role, bool allowed)
{
    var client = _factory.WithRole(role).CreateClient();
    var response = await client.GetAsync("/api/records/review-queue");
    Assert.Equal(allowed ? HttpStatusCode.OK : HttpStatusCode.Forbidden,
        response.StatusCode);
}
```

Transitions, roles, routes and helpers are fabricated. Replace them with the
source-backed decision/access matrix, including applicable boundaries and side
effects. Retain executed evidence for every required parameterized case; these
fragments do not establish full workflow or identity parity.
