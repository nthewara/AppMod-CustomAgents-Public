---
name: legacy-code-assessment
description: "Extract a complete, traceable inventory from a legacy application's source code so nothing is lost during modernization. Produces five artifact sets — business function logic / business rules, data objects (DTOs/ViewModels), domain entities, features (user scenarios), and integrations — as both human-readable Markdown and machine-readable YAML with stable IDs. Use when asked to assess, inventory, reverse-engineer, document, or extract requirements/behavior from legacy source (e.g. ASP.NET MVC/WebForms, LINQ-to-SQL, ExtJS) before a rewrite. Target planning follows the selected target state package and confirmed decisions. NOT for writing new code (use implementation guidance compatible with the confirmed target) or verifying coverage (use modernization-parity-check)."
---

# Legacy code assessment

Reverse-engineer a legacy codebase into five interlocking artifact sets that
capture **everything a modernization must preserve**. Output is dual-format:
Markdown for humans, YAML for the parity check and the modernization tracks.

Read `.github/instructions/modernization.instructions.md` first for the
ID scheme, folder layout, target state package protocol, and parity lifecycle.
Load the selected package and applicable supporting documents before
target-dependent assessment planning, including its planning-phase documents
for architecture and dependency mapping. Reconcile them with confirmed decisions
in `assessment/architecture.md`. Without a package, use confirmed target decisions;
do not assume a frontend framework, backend runtime, database, or cloud provider.
Distinguish proposed requirements from approved decisions. Source inventory may
proceed while target choices remain open; label unresolved target choices rather
than inventing replacements or treating a package as approval.

## When to use

- Before any rewrite, to build the source-of-truth inventory.
- When the user says: assess / inventory / reverse-engineer / "extract business
  logic" / "what does this app do" / "document the domain" / "find integrations".

## The five extractions

Run them in this order — later extractions reference earlier IDs.

### 1. Domain entities → `ENT-###`

Persisted business objects (map to DB tables / ORM entities).

Where to look:
- `*.Model/` and `*.DAL/Model/` classes, LINQ-to-SQL `*.designer.cs`, EF entities.
- DB project tables / `CREATE TABLE` scripts.

Capture per entity: ID, name, purpose, key fields (name + type + meaning),
primary key, relationships (FK → other `ENT-###`), source file path(s),
persistence (table name), and any enum-typed fields.

### 2. Data objects / DTOs → `DO-###`

Transport/shape objects that cross a boundary but are **not** persisted:
ViewModels, request/response JSON shapes, API contracts.

Where to look:
- `ViewModel/` folders, controller action params/returns, JS `Ext.encode` payloads,
  AJAX request/response bodies.

Capture per DTO: ID, name, direction (request / response / view), fields, the
`ENT-###` it maps to/from, the mapper class if any, source path.

### 3. Business rules / function logic → `BR-###`

The actual behavior: validation rules, calculations, state transitions,
authorization rules, workflow steps.

Where to look:
- BLL managers (`*Manager.cs`), validation managers/dictionaries, controller
  action bodies, stored-proc logic, client-side validation in JS tabs.

Capture per rule: ID, name, statement (precise "when/then"), category
(validation | calculation | authorization | workflow | lifecycle), trigger,
inputs (`ENT/DO` refs), outputs/effects, source path + method, and the
`FEAT-###` it belongs to. Be exhaustive on workflow state machines (e.g. an
application's status transitions) and role-based visibility rules — these are
the most commonly dropped behaviors.

### 4. Features → `FEAT-###`

User-facing capabilities / scenarios. The unit a stakeholder recognizes.

Where to look:
- Controllers + their views + the JS screens that drive them; menu definitions;
  area structure.

Capture per feature: ID, name, actor/role(s), user scenario (Given/When/Then),
the screens/views involved, entry routes/endpoints, the `BR-###`, `ENT-###`,
`DO-###`, and `INT-###` it touches, success criteria, and source paths.

Use the application overview to orient the code agent: explain the purpose,
main actors, and how the main workflows and shared dependencies fit together.
In `features.md`, give each feature a concise, source-linked summary of who
uses it, what starts it, and what outcome it delivers. Link the detailed
registry entries and controlling source instead of duplicating them in the
summary. Keep the required structured evidence and coverage records; the
handoff is a reference for locating behavior, not a reconstruction of the code.

### 5. Integrations → `INT-###`

Every external dependency and side-effecting boundary.

Where to look:
- Auth (LDAP/AD, membership/role providers), email/SMTP, scheduled jobs (SQL
  Agent), reporting (SSRS), web service references, file system, caching.

Capture per integration: ID, name, type (auth | email | scheduler | reporting |
webservice | filesystem | cache | other), direction (inbound/outbound),
protocol, current implementation (file path), data exchanged, and a
`target_hint` based on the selected package and confirmed decisions.
If no compatible target is confirmed, record the choice as unresolved rather
than defaulting to a provider or framework. Tag `track:` using the shared scheme.

## Two planning artifacts

Alongside the five inventories, produce two artifacts that orient the reader and
the modernization tracks. They are **planning context, not parity items** — they
are never seeded into the parity matrix.

### A. Architecture: current → target

File: `architecture.md` (+ `diagrams/architecture-current.md` and
`architecture-target.md`).

Describe the **current** architecture and the **target** architecture the
program is moving to (the selected package and confirmed target decisions), so a
reviewer can see the shape of the change before reading the inventories.

Capture:
- **Current architecture** — the pattern (e.g. layered MVC + thick BLL over
  LINQ-to-SQL), the layers/projects and how requests flow, the client tier, IoC,
  and where cross-cutting concerns (auth, logging, caching, config, validation)
  live. One Mermaid diagram (`architecture-current.md`).
- **Target architecture** — the applicable components, boundaries, communication
  contracts, persistence, cross-cutting concerns, and hosting from the selected
  package and confirmed decisions. Do not require a SPA, API, ORM, or cloud
  service when the target does not use one. Label proposed components and
  unresolved alternatives explicitly. One Mermaid diagram
  (`architecture-target.md`).
- **Cross-cutting concern shifts** — a table: concern → current → target →
  rationale (auth, ORM, validation, DI, logging, caching, config, jobs,
  reporting, file storage). Reference the `INT-###` it relates to.

Ground current-state claims in source files and target-state claims in package
documents or recorded decisions. Record package path, version, available revision,
accepted requirements, and deviations in `architecture.md`. Do not invent target
components; record open choices as `open_questions`. Package engineering
requirements are planning context, not legacy inventory or parity items.

### B. Dependency & library mapping → `DEP-###`

File: `dependency-mapping.md` (+ `registry/dependencies.yaml`, validated against
`schemas/dependencies.schema.json`).

Inventory every legacy third-party package / framework dependency and map it to
its replacement, retention, or removal under the selected package and confirmed
target decisions. Record unresolved mappings explicitly.

Where to look:
- `packages.config`, `*.csproj` `PackageReference`, `Web.config`
  `<assemblies>` / `<httpHandlers>`, `SharedBinaries/`, `packages/`, and any
  client-side `package.json` / vendored JS (ExtJS, jQuery, Microsoft AJAX).

Capture per dependency: ID (`DEP-###`), legacy name, version (if known),
category (orm | ioc | logging | ui-client | bundling | testing | mail |
reporting | directory | serialization | framework | other), purpose, the
modern replacement (name + target package), `track`, and source path. Record
"no direct replacement / drop" explicitly when a dependency disappears (e.g. a
bundler subsumed by the confirmed target's build tooling).

## Procedure

1. **Confirm scope & inputs.** Identify the source root(s). Pull in corroborating
   evidence if present: `reports/Modernization-Analysis-Report_*.md` and
   `reports/backlog/*.csv`. Confirm whole-app vs subset with the user if unclear.
   Load the target state package and applicable planning documents using the
   shared protocol; retain open target decisions without blocking source inventory.
2. **Survey the solution.** List projects/modules and their responsibilities so
   extractions are anchored to real paths. For large codebases, dispatch the
   `Explore` subagent per layer (model, BLL, DAL, controllers, client JS).
3. **Extract in order** (entities → data objects → rules → features →
   integrations), assigning IDs per the scheme. Cross-link as you go.
4. **Emit artifacts.** For each set, fill the Markdown template in
   `templates/` and the YAML conforming to `schemas/`. Write to the
   `assessment/` layout from the instructions file.
5. **Generate diagrams.** An ER diagram (`diagrams/er-diagram.md`) from
   entities + relationships, and a context diagram (`diagrams/context-diagram.md`)
   from integrations. Diagram files are Markdown with the diagram in a fenced
   ` ```mermaid ` block — never the raw `.mmd` extension.
6. **Write the two planning artifacts.** `architecture.md` (current → target,
   with `diagrams/architecture-current.md` + `architecture-target.md`) and
   `dependency-mapping.md` (+ `registry/dependencies.yaml`). These are not parity
   items.
7. **Write `overview.md`** — it must **open with an executive summary for a
   C-level reader / app owner** (what the app is, who uses it, business
   capabilities, current vs target stack at a glance, modernization approach, and
   a risk/effort read-out), **then** the deep-dive: counts per artifact type, the
   module map, top risks, and a coverage statement ("N features, M entities, …
   all catalogued").
8. **Hand off to parity.** Do not advance any status; leave the parity seeding to
   the `modernization-parity-check` skill / `legacy-assessment` agent so every
   item starts at `NotStarted`. Architecture and dependency artifacts are **not**
   seeded into the matrix.

## Quality bar

- Every YAML record validates against its schema in `schemas/`.
- Every `BR/DO/FEAT` references at least one real source path.
- No orphan references: every ID mentioned in a cross-link exists.
- Workflow state machines and role-based authorization are captured as explicit
  `BR-###` rules, not prose asides.
- `overview.md` opens with a C-level executive summary before any deep-dive.
- `architecture.md` shows both current and target with a Mermaid diagram each;
  `dependency-mapping.md` maps every legacy package to a modern target (or an
  explicit "drop"). Neither is seeded into the parity matrix.
- Unknowns are recorded as `open_questions`, never guessed.

## Resources

- `templates/` — one Markdown template per extraction + `overview.md` +
  `architecture.md` + `dependency-mapping.md`.
- `schemas/` — JSON Schema for each registry YAML (incl. `dependencies.schema.json`);
  validate before finishing.
- `reference/.netframework-extraction-heuristics.md` — where-to-look patterns by legacy stack
  (ASP.NET MVC/WebForms, LINQ-to-SQL, ExtJS, SQL Agent, SSRS, LDAP, and the
  dependency manifests / cross-cutting concerns for the two planning artifacts).
