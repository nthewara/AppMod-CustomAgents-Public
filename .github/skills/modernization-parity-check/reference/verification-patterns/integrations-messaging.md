# Integrations and messaging

## Applies when

Select this pattern when the slice exposes or consumes API/wire contracts,
produces external effects, receives callbacks or processes messages. It applies
to synchronous and asynchronous boundaries without selecting a transport or vendor.

## Discover

- Trace producers, consumers and callbacks to their controlling handlers.
  Record transport, payload fields, headers, serialization, versions and
  authentication/access decisions where relevant.
- Identify accepted outcomes: response, persisted effect, delivery or authorized
  read. Distinguish application invocation from provider acceptance and completion.
- Trace errors, invalid responses, timeouts, cancellation, partial completion
  and recovery. Identify retry policy, correlation, deduplication keys, ordering
  and dead-letter handling only where evidenced or explicitly required.
- Record repeated-request/message behavior and its side effects. Do not assume
  exactly-once, at-least-once, ordering or idempotency guarantees.
- Identify which application, vendor or infrastructure checks prove each layer.
  Record approved contract mappings and unresolved access/runtime dependencies.

## Verify

- Assert request/response or event shapes, required fields, nullability, enum
  values, date/time and decimal formats, headers and access decisions where
  applicable. Expected shapes come from legacy evidence or approved mappings.
- Verify observable success outcomes through the relevant runtime boundaries,
  not only successful method returns. Assert persisted changes or delivery
  outcomes to the extent claimed.
- Exercise provider errors, timeouts, invalid responses, cancellation and
  partial failures, including what completes before retry or recovery.
- Assert evidenced retry, duplicate and ordering outcomes. Cover distinct
  repeated requests, deliveries or callbacks where their controlling paths differ.
- Verify dead-letter/replay or correlation behavior when applicable, including
  authorized recovery and resulting side effects.
- Use contract fixtures for deterministic application tests and approved sandbox
  or staging checks for live-provider claims. Keep approved differences and their
  assertions explicit.

## Evidence limits

A mock or notification spy proves invocation behavior, not successful vendor
delivery. An isolated handler test does not prove broker delivery, real identity
or infrastructure configuration. Record replaced layers, environment and revision.
Missing credentials, an unavailable sandbox or a skipped smoke test is a gap,
not a pass. Side-effecting calls, message publication and replay require an
approved isolated environment; do not select a replacement product from an example.

## Examples

Conditional .NET API fragment:

```csharp
[Fact]
public async Task Parity_FEAT_003_SubmitRecord()
{
    var client = _factory.CreateClient();
    var id = await _fixtures.CreateDraftAsync();
    var response = await client.PostAsync($"/api/records/{id}/submit", null);
    response.EnsureSuccessStatusCode();
    var record = await client.GetFromJsonAsync<RecordDto>($"/api/records/{id}");
    Assert.NotNull(record);
    Assert.Equal("Submitted", record.Status);
    Assert.Single(_notificationSpy.Sent, message => message.RecordId == id);
}
```

Conditional data-object contract fragment:

```csharp
[Fact]
public void Parity_DO_007_RecordContract()
{
    var expected = LegacyShape.LoadApprovedContract("DO-007");
    var actual = JsonShape.Of<RecordDto>();
    Assert.Equal(expected, actual);
}
```

Helpers, routes, records and outcomes are fabricated. Adapt to the actual
feature, linked rules and contracts. The contract fixture represents an approved
wire shape, not identical cross-language type names, and must not be generated
from the modern DTO. Add rejected inputs, unauthorized transitions, duplicates
and partial failures where applicable. The spy does not establish live delivery.
