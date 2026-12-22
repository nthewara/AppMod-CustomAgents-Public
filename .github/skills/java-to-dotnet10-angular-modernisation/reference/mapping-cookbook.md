# Java-to-.NET and Angular mapping cookbook

These are illustrative patterns, not extracted application facts or complete
implementations. Derive fields, routes, state transitions and assertions from
the selected registry records and cited source. Examples do not establish parity.

## Backend conversion conventions

Apply the selected target's development standards before converting C# code.
For Associations, follow the accepted
[development standards and C# verification requirements](../../../../target-state/development-standards.md),
including the `csharp-guidelines` skill and its stated severities. Consult the
linked upstream guidelines rather than copying them into this cookbook.
Record the installed skill version or source digest with verification evidence;
report an unavailable skill before relying on its review.

* Name application types and members for their responsibility rather than
  mechanically retaining Java `Impl`/`DAO` suffixes. Keep legacy names in evidence
  links and preserve existing public/serialized names unless change is authorized.
  Follow the adopted naming guidance, including camelCase private fields without
  underscore prefixes. Preserve interface-required names and the accepted
  `Parity_<ID>_` test-name exception.
* Use constructor injection and register compatible lifetimes with
  `Microsoft.Extensions.DependencyInjection` at the composition root. Do not
  introduce service location or manually construct injected dependencies.
* Make supported I/O asynchronous with `Task`/`Task<T>` and propagate
  `CancellationToken` through API, use-case and persistence calls. Where optional,
  put `CancellationToken cancellationToken = default` last. Do not make pure
  calculations asynchronous or add `.Result`, `.Wait()` or `Task.Run` to disguise
  blocking I/O. Respect completion/compensation boundaries after commit.
  For application-defined names, apply the adopted
  [async naming guidance (AV1755)](https://csharpcodingguidelines.com/naming-guidelines/#AV1755);
  do not mechanically append `Async` to every new method or rename framework
  contracts such as `SaveChangesAsync`.
* Keep endpoints HTTP-focused; put domain rules and orchestration in their
  accepted layers. Map domain/validation failures consistently to safe Problem
  Details. Do not return stack traces, SQL or sensitive exception details.
* Commit at the use-case/unit-of-work boundary, not inside individual repository
  mutations. With Clean Architecture, Application calls an abstraction implemented
  by Infrastructure; it does not depend on EF Core to call `SaveChangesAsync`.
* Enable nullable reference types and distinguish absent, empty and default
  values. Resolve the adopted guideline's null-return recommendations against
  evidenced API/domain contracts; do not silently replace meaningful nulls with
  empty strings or collections. Record necessary exceptions. Prefer read-only
  collection contracts for materialized results where compatible; preserve
  approved streaming/paged response contracts.
* Extract meaningful fixed values to named constants/enums with evidenced values;
  preserve configurability rather than turning settings into constants. Do not
  mechanically extract every literal, validation text or HTTP status code.
* Use structured `ILogger<T>` logging with correlation and redaction, integrated
  with the accepted Serilog/Application Insights configuration. Surface failures;
  do not return success-shaped empty results or swallow cancellation.
  Use the approved mapper/validation approach; do not add frameworks by default.
* Supply XML documentation for public, protected and internal types/members as
  required by the adopted C# guidelines; use `inheritdoc` for interface
  implementations where appropriate. Keep inline comments for non-obvious intent.

Before marking converted application code complete, run the configured C#
formatter in verification mode, the full-solution analyzer build with warnings
as errors, and applicable tests against the final code. Review non-automatable
guidelines separately and record exceptions, commands, tool versions, exit codes
and tested revision. Formatting or parity tests alone do not establish C#
compliance. Missing mandatory checks block completion; do not weaken rules to pass.

## Java-to-C# type and query mapping

| Java source | Candidate target | Check before converting |
| --- | --- | --- |
| `Optional<T>` | Nullable reference/value type or existing result contract | Not-found versus error semantics; serialized presence |
| Primitive `long` / boxed `Long` | `long` / `long?` | Nullability, identifier range and JavaScript safe-integer limits |
| Primitive `boolean` / boxed `Boolean` | `bool` / `bool?` | Three-state flags and database encodings |
| `String` | `string` / `string?` | Blank/null, Unicode length, case/collation and trimming |
| `List<T>` | Internal `List<T>`; read-only public collection where suitable | Ordering, duplicate values, mutability and paging |
| `BigDecimal` | `decimal` when representable | Precision, scale, rounding and overflow |
| `LocalDate` | `DateOnly` | Date-only JSON and UI behavior; never shift through UTC |
| `Date`, `Timestamp`, `LocalDateTime` | `DateTimeOffset` for a known instant, or explicit local-time contract | Source zone/offset and database semantics; do not assume UTC |
| `Instant` / `OffsetDateTime` | `DateTimeOffset` | UTC storage policy, retained offset and serialization |

Use the accepted display timezone, not a hardcoded UTC offset. Keep date-only
values distinct from instants. `DateTimeOffset` preserves an offset, not a named
timezone or its daylight-saving rules; retain the zone separately when required.
JavaScript numbers also require explicit contracts for large IDs and money.
These are candidates, not permission to change established null or wire contracts.

Translate HQL filters to parameterized LINQ using typed values and projections;
carry evidenced predicates, joins, distinct behavior, null handling, sort order
and limits into the query. Use `AsNoTracking()` for read-only queries when no
tracked-state behavior is required. Apply filtering/order/paging in the database
when required; do not materialize early or introduce N+1 lazy-loading calls.
Compare result rows, totals and ordering against representative legacy fixtures.

## Spring service to application use case

Identify the user operation and its complete call/side-effect boundary before
splitting services. Spring bean scope, method interception and `@Transactional`
propagation are behavior, not annotations to delete mechanically.

For a transaction-bound service operation:

1. Identify reads, writes, validation, checked/unchecked exception handling and
   commit/rollback behavior, including calls through proxies.
2. Put domain rules in Domain and orchestration/external interfaces in Application.
3. Implement persistence and adapters in Infrastructure and registration in the
   API composition root using native dependency injection.
4. Choose EF Core unit-of-work/transaction boundaries explicitly. Several
   `SaveChangesAsync` calls or contexts do not automatically preserve JTA semantics.
5. Test the original success and rollback outcomes, plus partial external failure.
   A payment or notification must not be repeated accidentally by a database retry.

Do not add mediator frameworks, generic repositories, distributed transactions or
an outbox merely because of a pattern name. Where a changed delivery/consistency
mechanism is needed, obtain a decision and test the approved contract.

## Hibernate HBM to EF Core

Read both HBM files and database definitions. Document identifier generation,
composite keys, precision, nullability, lazy-loading dependencies, cascades,
optimistic concurrency and native queries before implementing mappings.

An illustrative mapping belongs in Infrastructure, not Domain:

```csharp
/// <summary>Maps amount records to the approved persistence schema.</summary>
internal sealed class AmountRecordConfiguration : IEntityTypeConfiguration<AmountRecord>
{
    /// <inheritdoc/>
    public void Configure(EntityTypeBuilder<AmountRecord> builder)
    {
        builder.ToTable("AMOUNT_RECORD");
        builder.HasKey(record => record.Id);
        builder.Property(record => record.Id).HasColumnName("RECORD_ID");
        builder.Property(record => record.Amount)
            .HasColumnName("AMOUNT")
            .HasPrecision(18, 2);
    }
}
```

The sample names and precision are not defaults. Use the approved schema mapping.
Specify generated-value and concurrency behavior from evidence. Tests must cover
saved values and query outcomes, not only EF model metadata.

Configuration classes can be `internal sealed`; EF Core 10 assembly scanning
supports non-public configuration types with a parameterless constructor. A
public `Configure` method implements `IEntityTypeConfiguration<T>`. If using
`ApplyConfigurationsFromAssembly`, remember that configuration order is
undefined and types requiring constructor parameters are skipped. Configure
those explicitly when needed. See [EF Core assembly configuration discovery](https://learn.microsoft.com/en-us/ef/core/modeling/#applying-all-configurations-in-an-assembly).

For SQL MI, use `Microsoft.EntityFrameworkCore.SqlServer`. Configure supported
authentication, connectivity, timeouts and retry behavior for the selected
environment. Do not embed credentials or assume provider selection proves
Oracle SQL compatibility.

## Money and rounding

An illustrative Java expression:

```java
amount.setScale(2, RoundingMode.HALF_UP);
```

For values representable as .NET `decimal`, the corresponding tie-breaking
choice is explicit:

```csharp
Math.Round(amount, 2, MidpointRounding.AwayFromZero);
```

Do not infer that every money rule uses this rounding mode or scale. Test
positive and negative ties, boundaries, overflow and intermediate calculations.
Java `BigDecimal` and .NET `decimal` do not have identical range or precision.
JavaScript numbers must not silently change a money contract in the browser.

## JSF and PrimeFaces to Angular

| Source behavior to inspect | Angular/API mapping | Required characterization |
| --- | --- | --- |
| View/session-scoped bean | Explicit client state and server-owned workflow state | Reload, back navigation, expiry and concurrent tabs |
| JSF converter/validator | Typed form controls and server validation | Blank/null values, formats, dependent fields and error messages |
| AJAX partial submit/update | Typed HttpClient call and component state update | Request fields, sequencing, loading and failures |
| PrimeFaces grid | Material table with approved pagination/filtering | Server/client ordering, totals, row access and selection |
| Multi-step form | Routes or explicit step state | Save/resume, validation, branching and duplicate submission |
| Download/stream action | Authorized API stream and browser download | File metadata, content, expiry and failure response |

Define API contracts before implementing a screen. Do not expose an entity or a
backing bean as a public DTO without checking compatibility and disclosure rules.
Use Angular reactive forms, typed services and Material components consistent
with the accepted version and design requirements.

### Session and workflow state

For every source field, record target ownership and lifetime rather than copying
the entire bean into a singleton. Client state is not an authorization boundary.

| Source field / use | Candidate target | Preservation checks |
| --- | --- | --- |
| Single-page form values | Typed reactive `FormGroup` in component | Initialize/reset and submit behavior; no new autosave |
| Multi-step wizard values | Wizard-route/feature-scoped service and step routes or approved stepper | Branching, previous/next validation and route teardown; avoid unintended app-wide lifetime |
| Search filters | Component state; URL query parameters only for approved sticky/shareable criteria | Reset/navigation behavior; never put sensitive criteria in URLs |
| Search results | API-backed observable/signal view model | Refresh after mutations; avoid stale session copies; retain selection behavior |
| Selected item | Route identifier and authorized API reload | No reliance on a passed entity object; not-found and cross-user checks |
| Durable draft | Server-owned draft only if save/resume is required and approved | Ownership, expiry, version conflicts and concurrent tabs; do not invent a DRAFT status |
| Upload reference | Match the observed immediate/deferred upload contract; store an opaque server ID after upload | Ownership, type/size checks, cleanup, retry and final attachment association |
| Select-all / UI flags | Local typed component state | Current-page versus all-matching selection; paging/filter changes |
| Validation / error text | Form errors or error view model from safe API responses | Exact approved wording, clearing/retry and multiple-message behavior |

For evidenced auto-upload, submit on selection and keep the server reference;
do not retain binary in shared wizard state. Browser file inputs may hold a
selection until upload for an approved deferred-upload flow. A failed wizard must
not orphan uploads or attach another user's file.

### Component and interaction mapping

Use version-supported Angular control flow (`@if`/`@for` where supported, or
`*ngIf`/`*ngFor` in an existing compatible application); do not mechanically
introduce deprecated directives. Standalone components declare the required
Material, forms, router and pipe imports.

| JSF / PrimeFaces source | Angular/API target | Behavior to preserve |
| --- | --- | --- |
| `h:form`, `h:panelGrid`, `fieldset` / `legend` | Reactive form, CSS grid, native semantic grouping | Labels, grouping, layout and keyboard order using the accepted design system |
| `p:messages`, `p:message` | Accessible summary and field-level errors / `mat-error` | Multiple/global/field messages and focus/announcement behavior |
| `p:inputText`, `p:inputTextarea` | `matInput` input/textarea plus typed validators | Required, min/max length, whitespace and matching server checks |
| `p:selectOneMenu`, `p:selectOneRadio` | `mat-select`, `mat-radio-group` | Option labels/values/order, null choice and dependent fields |
| `p:selectBooleanCheckbox` | `mat-checkbox` | Boolean meaning and dependent visibility; model any evidenced nullable/three-state contract explicitly |
| `p:calendar` and converters | Datepicker plus explicit date/instant contract | Format, locale, limits and timezone; calendar alone does not imply `DateOnly` |
| `p:fileUpload` | Accessible file control and typed upload client | Immediate/deferred contract, progress, limits, cancel/retry and server ID |
| `p:dataTable`, `p:column sortBy` | Material table, paginator and sort wired to data source/API | Page size/options, totals, default/tie-break order and selection scope |
| Row `commandLink` / view action | Router link for navigation; command for mutations | Run any evidenced side effects; use identifier routes and preserve access checks |
| `commandButton` action | Explicit submit handler or `type="button"` command | Validate, prevent duplicate saves and navigate only on success |
| `p:ajax listener`, partial `update` | Typed event and HTTP/state update | Submitted fields, dependencies, ordering and out-of-order response handling |
| `rendered`, `disabled`, read-only expressions | Explicit conditional rendering and control state | Every original business/role guard, including non-role conditions |
| Navigation outcome / `return null` | Approved route / remain and update state | Redirect parameters, initialization, back behavior and failed validation |
| `DisplayAlert`, global error helpers, message bundles | Approved snackbar, alert or field presentation | Exact resolved business wording; preserve blocking/modal semantics where relevant |

Material checkbox `indeterminate` is a presentation state, not an automatic
persisted null value. Define the form, API and database mapping for any third state.

Use `MatTableDataSource` only for an approved client-side dataset; server-paged
tables need API-backed paging/sorting and total counts. Match `rowsPerPageTemplate`,
sort fields and count wording when these are part of the observable contract.
Do not replace an evidenced record-count message merely because a paginator exists.

Use typed forms and `markAllAsTouched()` on invalid submit, with accessible feedback.
Model loading, empty, submitting, success, validation and recoverable failure
states. Clean up subscriptions using the project's supported lifecycle pattern.
Cancel or ignore stale searches, release loading state on success/error/cancel,
and avoid leaking raw `HttpErrorResponse` or server internals to users.

For wizard steps, check eligibility before navigation and protect direct entry;
enforce the same invariants server-side. Preserve reference-data initialization,
previous/next behavior, branching and final-submit semantics. A route guard is
not proof that accumulated data is valid or that draft ownership is enforced.
Carry approved concurrency/version checks through the API and persistence layer;
show the agreed conflict response and reload/retry behavior rather than silently
overwriting another edit.

Preserve approved legacy business text, field limits and alerts exactly, including
resolved message-bundle values. If an acceptance criterion, accessibility or
security requirement requires a change, record approval and test the revised
contract. Never preserve sensitive error disclosure merely to match legacy output.

## Security and external contracts

Map public/staff sign-in and account lifecycle separately from role and
resource-level authorization. MSAL sign-in is not evidence that the API enforces
association ownership. Test wrong issuer/audience, expiry, missing scopes and
cross-user access against the agreed matrix.

Use typed HTTP/SOAP/message/file adapters only where source contracts require them.
For unavailable vendor bindings, author tests of known contracts but disclose
that a mock does not verify the live provider. Do not choose a cloud mail,
messaging, reporting, cache or storage product without an accepted decision.

## Oracle-to-SQL MI conversion checklist

| Boundary | Decision and evidence needed |
| --- | --- |
| `NUMBER`, `DATE`, timestamps, LOBs and empty strings | Approved type/null/format mappings; value and boundary tests |
| Sequences and generated identifiers | Generation, gaps, allocation timing and reference stability |
| Native SQL, functions and pagination | Equivalent results, parameterization, collation and deterministic order |
| Packages, triggers and audit/history | Every linked rule, invocation path, history version and rollback outcome |
| Oracle Text and database jobs | Explicit replacement and refresh/schedule/retry semantics |
| Multiple datasources/JTA | Ownership, atomicity expectations, reconciliation and partial failure |
| Migration and cutover | Approved schema/data scripts, reconciliation, recovery and rollback rehearsal |

### Oracle-to-T-SQL quick reference

These are candidates, not global search-and-replace rules. Retain parameterization
and validate representative values, result ordering and execution behavior.

| Oracle expression / construct | T-SQL candidate | Semantic trap / required check |
| --- | --- | --- |
| `NVL(x, y)` | `COALESCE(x, y)` or explicit null expression | Type precedence, implicit conversions and empty-string/null behavior differ |
| `SYSDATE`, `SYSTIMESTAMP` | Approved local/UTC clock expression such as `SYSDATETIMEOFFSET()` or `SYSUTCDATETIME()` | Source clock timezone, offset and precision; never silently reinterpret local time as UTC |
| `ROWNUM <= :n` | Ordered `TOP (@n)` / `OFFSET ... FETCH` query | Oracle filter/order stage and deterministic tie-breaks; nested queries may be needed |
| `LISTAGG` | `STRING_AGG` with evidenced `WITHIN GROUP` ordering | Nulls, duplicates, output length and overflow behavior |
| Scalar `SELECT ... FROM DUAL` | Scalar `SELECT` without `FROM` | Check whether the expression has side effects or sequence allocation |
| `DECODE` | `CASE` expression | Oracle null-equals-null and implicit conversion semantics need explicit handling |
| `MINUS` | `EXCEPT` | Duplicate removal, data types, collation and supported SQL feature versions |
| String `\|\|` | `CONCAT` or `+` with explicit casts/null handling | Empty/null semantics, numeric conversion, truncation and collation |
| `sequence.NEXTVAL` | SQL sequence or approved identity mapping | Preallocated IDs, shared sequences, allocation timing and gaps; identity is not automatic |
| `CONNECT BY PRIOR` | Recursive CTE | Root selection, sibling order, cycles, path/level values and recursion limits |
| Package / function / trigger | Approved T-SQL object or application service | All callers, autonomous transactions, audit rules, side effects and atomicity |

Choose package destinations from accepted ownership and transaction decisions,
not application-specific package names. Keep scripts/migrations in the existing
approved structure and do not generate EF migrations over externally owned data.
Compare schema constraints, generated keys, query outputs, calculations and
rollback outcomes; verify both empty-string and null cases explicitly.

Do not present SQL MI's SQL Server compatibility as Oracle compatibility. A local
SQL Server test can cover some relational behavior but cannot attest to SQL MI
networking, identity or managed-service behavior. Bind each claim to the
environment and revision actually tested.
