---
name: dotnet10-react-modernization
description: "Transform legacy ASP.NET MVC/WebForms + ExtJS code into a .NET 10 Web API backend and a React + TypeScript + Tailwind frontend, feature by feature, driven by the legacy assessment registry and keeping the parity matrix updated. Provides the legacy→modern mapping rules (LINQ-to-SQL→EF Core, MVC controllers→minimal/controller APIs, ExtJS grids/forms→React+shadcn/ui, jQuery/Microsoft AJAX→fetch/react-query, server validation→FluentValidation+Zod), project scaffolding, and per-item modernization workflow. Use when building/porting the modern app. NOT for inventorying the legacy app (use legacy-code-assessment) or Azure infra (use azure-target-deployment)."
---

# .NET 10 + React modernization

## Applicability

Use only for an assessed legacy ASP.NET MVC/WebForms and ExtJS source with a
confirmed .NET 10/React target compatible with this skill's data and architecture
assumptions. This is not Java-to-.NET or Angular guidance. Read the accepted
profile first; if it conflicts with these defaults, select compatible migration
guidance rather than substituting React or changing the profile.

Port the legacy app to the locked target stack — **.NET 10 Web API** backend and
**React (TypeScript) + Tailwind** frontend — one assessment item at a time,
advancing the parity matrix as you go.

Read `.github/instructions/modernization.instructions.md` for the target stack,
ID scheme, and parity lifecycle. Consume the assessment registry
(`assessment/registry/*.yaml`) as the spec; treat the legacy source as the
behavioral oracle.

## Solution layout (target)

The whole modern app lives in **one consolidated folder** named
**`<App>.Modern`**, where `<App>` is the application name. Backend, frontend, and tests are
siblings under it — never split across the workspace root. See
`.github/instructions/modernization.instructions.md` → "Modern application
output layout" for the locked rules.

```
<App>.Modern/                 # one folder holds the whole modern app
  <App>.Modern.slnx           # SLNX solution (inside the folder)
  global.json                 # pins .NET 10 SDK + Microsoft.Testing.Platform runner
  api/                        # .NET 10 Web API host
    Endpoints/          # minimal-API endpoint groups or controllers per feature
    Application/        # use-cases / handlers (ports of BLL managers)
    Domain/             # entities + value objects + enums (ports of .Model)
    Infrastructure/     # EF Core DbContext, repositories, integrations
    Validation/         # FluentValidation validators (ports of ValidationManager)
    Contracts/          # request/response DTOs (ports of ViewModel/)
  web/                  # React + Vite + TypeScript + Tailwind + shadcn/ui
    src/features/<feat>/ # one folder per FEAT-### (components, hooks, api)
    src/components/ui/   # shadcn primitives
    src/lib/api/         # typed client (fetch + react-query)
  tests/
    Api.Tests/            # xUnit unit + integration (WebApplicationFactory)
    web-e2e/              # Playwright
```

All `modern_artifact` paths recorded in the parity matrix are workspace-relative
and begin with `<App>.Modern/` (e.g.
`<App>.Modern/api/Domain/Entities/<Entity>.cs`).

## Mapping rules

### Backend

| Legacy | Target (.NET 10) |
|---|---|
| LINQ-to-SQL `*.designer.cs` + `*DataContext` | EF Core 10 `DbContext` + entity configs; preserve table/column names and keys (see `ENT` records) |
| Soft-delete / `IsDeleted` / tenant `WHERE` predicates repeated in queries | EF Core 10 **named query filters** (multiple per entity, selectively disabled with `IgnoreQueryFilters("name")`) |
| DAL `Repository` + `RepositoryProvider` factory | EF Core `DbSet` + thin repository or direct handler; keep transaction boundaries |
| BLL `*Manager.cs` | use-case handlers in `Application/`; one public method → one handler |
| `ValidationManager` / `ValidationDictionary` | FluentValidation validators (and/or ASP.NET Core 10 built-in minimal-API validation); return RFC 7807 `ProblemDetails` |
| MVC controllers + areas | minimal-API endpoint groups (or controllers) grouped by feature area, documented via the built-in `Microsoft.AspNetCore.OpenApi` document (no Swashbuckle) |
| `ViewModel/` + mappers | request/response DTOs (records) + Mapperly/manual mapping (see `DO` records); serialize with `JsonSerializerOptions.Strict` |
| Webform auth + LDAP/AD | Entra ID JWT bearer (`Microsoft.Identity.Web`); `[Authorize]` policies per role (see `INT` auth + authz `BR`s) |
| log4net | `Microsoft.Extensions.Logging` + OpenTelemetry (set `ActivitySource` telemetry-schema URL) |
| `System.Net.Mail` Email.cs | injected `IEmailSender` (ACS Email impl lives in Infrastructure; see azure track) |
| ExtJS / SQL natural-sort of reference numbers | `StringComparer.Create(culture, CompareOptions.NumericOrdering)` server-side |
| Stored procs (reports/reminders) | keep on Azure SQL; call via EF Core `FromSql`/Dapper; reminder jobs move to a timer (azure track) |

### Frontend

| Legacy | Target (React) |
|---|---|
| `.aspx` views + ExtJS viewports | route + page component per feature (`react-router`) |
| ExtJS `GridPanel` (+ RowActions, HeaderFilters) | shadcn `DataTable` (TanStack Table) |
| ExtJS `FormPanel` + card/wizard layout | `react-hook-form` + a stepper; one sub-form per wizard step (see `FEAT` scenarios) |
| ExtJS field validators | Zod schema + `react-hook-form` resolver; mirror server FluentValidation |
| Microsoft AJAX / jQuery `Ext.Ajax.request` | typed `fetch` client + `@tanstack/react-query` |
| `Ext.Window` modals | shadcn `Dialog` |
| `notification.window.js` toasts | shadcn `toast` / `sonner` |
| ExtJS stores | react-query queries/mutations |
| inline styles / theme | Tailwind utility classes + design tokens |

## Use .NET 10 / C# 14 idioms

The target is fixed at .NET 10 (LTS) with C# 14. Prefer the modern idioms below
over straight-across ports of legacy patterns — they are the reason for choosing
.NET 10, and most are zero-cost (runtime JIT/GC and stack-allocation wins apply
automatically once you retarget).

- **EF Core 10 named query filters** — replace repeated `IsDeleted == false` /
  tenant predicates with named global filters; disable selectively per query with
  `IgnoreQueryFilters(["SoftDelete"])` instead of duplicating `Where` clauses.
- **C# 14 field-backed properties** — when a ported `BR` needs custom get/set
  logic (trimming, normalization, derived state), use the `field` keyword instead
  of declaring a manual backing field.
- **Built-in OpenAPI** — use `AddOpenApi()` / `MapOpenApi()` from
  `Microsoft.AspNetCore.OpenApi` to produce the API document the typed React
  client is generated from. Do not add Swashbuckle unless a hosted Swagger UI is
  explicitly required.
- **Hardened JSON** — configure `JsonSerializerOptions.Strict` (or at minimum
  `AllowDuplicateProperties = false`) on the API so duplicate / unmapped
  properties are rejected at the boundary.
- **Null-conditional assignment** — use `x?.Prop = value` and `??=` to simplify
  the null-guard ladders common in ported BLL code.
- **`TimeProvider`** — inject `TimeProvider` (not `DateTime.Now`) so workflow /
  reminder date rules are testable.

## Migration risks (.NET 10 breaking changes)

Watch for these when porting — they change behavior versus the legacy .NET
Framework app and map directly to known integrations:

- **Serialization** — `System.Text.Json` now rejects property-name conflicts, and
  `XmlSerializer` no longer ignores `[Obsolete]` members. Re-validate any legacy
  SOAP / SSRS / XML payload shapes (`INT` web-service + report records).
- **Email** — `MailAddress` now rejects addresses with consecutive dots. Validate
  recipient data when porting the email integration (`INT` email record).
- **Auth** — LDAP `DirectoryControl` parsing is stricter; an extra reason to move
  AD/LDAP auth to Entra ID rather than lift-and-shift.
- **Hosting / containers** — default .NET base images are now Ubuntu, the runtime
  no longer installs a default `SIGTERM` handler (implement graceful shutdown),
  and `BackgroundService` runs all of `ExecuteAsync` as a task — relevant to the
  reminder-job port (coordinate the host with the azure track).
- **Build** — `PackageReference` without a version now errors, `dotnet new sln`
  defaults to the SLNX format, and framework-provided packages are pruned (don't
  re-add e.g. `System.Linq.AsyncEnumerable`).

## Per-item workflow

For each `FEAT-###` (drive top-down; pull its `ENT/DO/BR/INT` refs):

1. **Read the spec** — the `FEAT` record + every linked `BR`, `ENT`, `DO`, `INT`
   from the registry. Open the cited legacy files to confirm behavior.
2. **Set status** `InProgress` in the parity matrix (via
   `modernization-parity-check`).
3. **Backend** — port entities (if not done), the use-case handler(s),
   validators, DTOs, and the endpoint(s). Preserve every `BR` exactly; record any
   intentional change in the matrix `notes`.
4. **Frontend** — build the feature folder: api hooks, form/grid components,
   page, route, validation schema.
5. **Parity tests** — author the tests named `Parity_<ID>_<name>` per the
   `modernization-parity-check` patterns (xUnit for rules/entities/DTOs/API,
   Playwright for UI flows).
6. **Run tests**; when green, set `modern_artifact` + `parity_test` and advance
   status to `Verified`. Otherwise `Implemented` and note the gap.
7. **Update** the matrix and move on. Never mark `Verified` without a passing test.

## Definition of Done (per feature — full implementation, no stubs)

A feature is **not** done — and may not be left as the agent's stopping point —
until **all** of the following exist on disk and pass. Partial backend-only work
is not acceptable; do not move to the next feature until this one is fully done.

- [ ] **Entities** for every linked `ENT` ported (table/column names + keys preserved).
- [ ] **DTOs** for every linked `DO` ported (field names stable where consumers depend on them).
- [ ] **Validators** reproducing every linked `BR` validation rule verbatim.
- [ ] **Handler(s)** reproducing every linked `BR` workflow/authorization branch verbatim.
- [ ] **Endpoint(s)** wired, returning RFC 7807 `ProblemDetails` on 400.
- [ ] **React feature folder**: api hooks, form/grid component(s), page, route, and a Zod schema mirroring the server validation.
- [ ] **`Parity_<ID>_<name>` tests** authored for the feature and every linked `BR/ENT/DO`.
- [ ] `dotnet build` **and** the web typecheck succeed.
- [ ] `dotnet test` (and the feature's Playwright flow) run and are **green**.
- [ ] The matrix records only `modern_artifact` paths and `parity_test` names that exist on disk.

## No phantom progress (hard rule)

Never record a `modern_artifact`, a `parity_test`, or an advanced status for a
file you did not actually create.

- Before writing any `modern_artifact` path, confirm the file exists (read it or
  list the directory).
- Before advancing to `Implemented`, confirm the solution **builds**.
- Before advancing to `Verified`, confirm the named test **exists and passes** in
  a real `dotnet test` / Playwright run — not a planned or assumed pass.
- At the start of every run, reconcile: reset any entry whose recorded files are
  missing on disk back to the status its real on-disk evidence supports.

## Conventions

- Preserve persisted **table and column names** and keys so the existing Azure
  SQL schema and stored procs keep working (the data is not being re-modeled).
- Re-assert client validation on the server — never trust the React layer alone.
- Keep DTO field names stable where an external consumer or report depends on
  them; otherwise clean up names and record the mapping in the `DO` notes.
- Auth/email/blob/cache concrete bindings are owned by the **azure** track; here,
  depend on interfaces (`IEmailSender`, `IBlobStore`, `ICache`, Entra policies).

## Resources

- `reference/mapping-cookbook.md` — worked before/after snippets per pattern.
- `reference/project-scaffold.md` — exact `dotnet new` / Vite setup commands and
  package list for .NET 10 + React + Tailwind + shadcn/ui.
