---
name: java-to-dotnet10-angular-modernisation
description: "Port assessed legacy Java to .NET 10 and Angular, using the accepted target profile and passing parity evidence. Covers Spring, Hibernate, JSF and Oracle migration risks. Not for Java upgrades, React, source inventory or infrastructure deployment."
---

# Java to .NET 10 and Angular modernisation

## Overview

Rebuild assessed Java behavior as a .NET 10 API and Angular application, one
complete feature slice at a time. Use the assessment registry as the specification
and read-only legacy source as the behavioral oracle. The accepted target package
controls architecture, data, identity, UI, observability and delivery requirements;
this skill does not replace those decisions.

Supported mapping guidance covers Spring services/security, Hibernate HBM/native
SQL, JSF/PrimeFaces server-rendered flows, and Oracle conversion. Apply a mapping
only when the source evidence supports it. For another Java framework, missing
contracts or an unsupported target, report the gap before dependent implementation.
Do not silently treat this as a Java version upgrade or use React scaffolding.

For an accepted SQL MI profile, use Azure SQL Managed Instance, not Azure SQL
Database. EF Core's SQL Server provider supports this target. Do not invent a
SQL MI provider or assume SQL MI runs PL/SQL, Oracle Text or Oracle jobs.
Other database destinations require compatible conversion guidance, not a fallback.

## Prerequisites

* Read the shared modernization instructions supplied by the caller.
* Load and use `modernization-parity-check` alongside this skill, before
  reconciling or updating parity records. It owns parity traceability, test
  locators, evidence requirements, status transitions and applicable
  coverage/completeness gates; this skill supplies Java-to-.NET/Angular
  implementation guidance. If the parity skill is unavailable, report the gap
  and stop work that depends on it.
* Locate the assessment root, feature/entity/DTO/rule/integration registries and
  parity matrix. Preserve stable IDs and distinguish source facts from proposals.
* Read the selected input and target manifests, when present, and relevant
  supporting documents. Reuse recorded acceptance, deviations and missing
  decisions; do not ask for accepted choices again. Check declared supplementary
  evidence for selected features without replacing canonical IDs.
* When the authorized slice includes an approved Azure application integration,
  load and use `azure-application-readiness` alongside this skill during adapter
  implementation, not as a required later phase. It covers .NET service clients,
  credentials, configuration, telemetry and explicit local development; this
  skill retains migration/behavior ownership and the target retains service
  choices. If unavailable, stop dependent Azure-binding work. Functions,
  scheduled workers and provisioning remain outside that companion's scope.
* Apply the selected target's C# coding and review standards. Discover and use
  any skill required by those standards; if it is unavailable, report the gap
  before relying on its review. Resolve conflicts with accepted requirements.
* Load applicable selected Angular and integration references through the
  target's standards index, including for changes to existing features. Check
  applicability, version compatibility and provenance; surface uncertainty and
  conflicts rather than treating guidance as an approved mandatory requirement.
* Identify required lint, formatter, analyzer, build and test commands with their
  application working directories. Baseline an existing application before
  edits. When no application exists, establish and validate the first baseline
  after authorized scaffolding and before feature work. A missing mandatory
  script or configuration is a setup gap, not an optional check.
* Confirm implementation scope, output root, module ownership and repository
  boundaries. Package acceptance alone does not authorize implementation.
* Before scaffolding, resolve compatible, supported .NET 10 SDK, EF Core 10,
  Angular, TypeScript, Node.js, Angular Material and MSAL versions. Honor the
  profile's version constraints; never install floating latest versions to
  bypass a conflict.
* Use the repository's available .NET, Node.js and package-manager tooling on
  Windows, Linux or macOS. Report missing tools before commands that require them;
  do not install them merely by loading the skill.

## Quick start

1. Select the requested features and their linked records; inspect cited Java,
   XHTML, XML, database and integration source to confirm behavior.
2. Verify source/target compatibility and load only the required
   [mapping patterns](reference/mapping-cookbook.md).
3. Use the [scaffold recipe](reference/project-scaffold.md) only after its
   decisions are resolved. Reuse an existing compatible application instead.
4. Implement and verify each complete feature using the workflow below and the
   shared parity-check capability. Do not advance status from a recipe or example.

## Mapping responsibilities

| Observed source | Target responsibility | Preservation evidence |
| --- | --- | --- |
| Spring services and dependency injection | Application use cases and native .NET DI | Call boundaries, service lifetimes, validation and side effects |
| Spring Security, LDAP and server sessions | Accepted API authorization and SPA identity flow | Roles, resource ownership, public/staff lifecycle, denied and expired access |
| Hibernate HBM, DAOs and JTA | EF Core mappings and explicit persistence/transaction boundaries | Keys, cascades, query results, concurrency, rollback and cross-store behavior |
| JSF/PrimeFaces backing beans and XHTML | Angular routes/components/forms and explicit HTTP contracts | View/session state, navigation, validation, downloads and multi-step behavior |
| Java transport objects and serializers | Explicit API DTOs and typed Angular clients | Required fields, nullability, formats, enums, dates and compatibility |
| Oracle DDL, packages, triggers and search/jobs | Approved SQL MI conversion or explicitly selected replacement | Data reconciliation, ordering, generated values, audit history and failure/retry behavior |
| SOAP/REST, JMS, files, payments and reports | Interfaces and approved adapters | Payloads, sequencing, idempotency, external errors and partial failures |

Use the accepted architecture, not a one-class-per-class translation. With Clean
Architecture, Domain is independent of ASP.NET Core and EF Core; Application
defines use cases and external ports; Infrastructure implements persistence and
adapters; API composes dependencies and exposes explicit contracts.

Do not infer microservices from Maven modules. Do not migrate an externally owned
store such as a separate finance database because the application uses it.

## Per-feature workflow

1. Read the feature and every linked rule, entity, DTO and integration record.
   Review applicable supplementary feature references against legacy source.
   Characterize legal/illegal transitions, authorization, errors, persistence,
   side effects and UI state. Missing runtime baselines remain evidence gaps.
2. Reconcile recorded files and status with disk, then set the selected work to
   `InProgress` through the parity workflow.
3. Implement applicable domain/use-case behavior, contracts, server validation,
   endpoints, persistence mappings and adapters. Preserve approved transaction
   boundaries; a local database transaction does not make an external side effect atomic.
   Apply the Azure-readiness companion to approved Azure bindings in this slice.
   Preserve an explicit local build/debug path, and distinguish local/emulator
   results from real-service evidence without weakening feature or parity gates.
4. Implement Angular routes, typed API calls, Material components and reactive
   forms where the feature has UI. Model loading, empty, validation and failure
   states explicitly. Client validation never replaces server authorization.
5. Test against the registry and legacy behavior, not merely the new implementation.
   Use actual discoverable parity test names, including the relevant IDs.
6. Run required frontend lint, C# formatter/analyzer checks, backend/frontend
   builds, type checks, unit/integration tests and browser flows. Inspect actual
   exit codes, fix in-scope failures and rerun affected checks after the final
   source, configuration or dependency change. Only passing builds and all
   mandatory code-quality gates permit `Implemented`; named passing parity
   evidence is additionally required for `Verified`.
7. Record existing artifact paths, test locators, approved deltas and outstanding
   dependencies, plus check commands, working directories, tool versions,
   exit codes and logs tied to the tested revision and working-tree state.
   Complete the feature before taking another dependent feature.
   If required services, decisions or evidence are unavailable, report the block;
   never substitute a stub, a skipped test or an assumed success.

Do not weaken rules, expand ignores, add unapproved suppressions or hide failed
exit codes to obtain a pass. Missing mandatory tools or unexecuted checks block
completion. Preserve accepted, narrowly scoped exceptions such as parity naming.

## Migration risks and data verification

* Java `BigDecimal` has a wider range than .NET `decimal`. Test precision,
  rounding, overflow and serialized money values from actual rules.
* Test Java/C# null/default behavior, string equality, case/accent ordering,
  enum values, exception-to-HTTP mappings, timezone and daylight-saving edges.
* Oracle empty-string/null semantics, `NUMBER` precision, `DATE`/timestamp
  behavior, sequences, composite keys, pagination and native SQL require explicit
  mappings. Preserve logical contracts; do not force identical physical types.
* Characterize Spring transaction propagation and rollback rules, Hibernate flush
  behavior and WebLogic JTA before choosing EF transaction boundaries. Retry only
  operations whose side effects are safe to repeat.
* Account for procedural rules, audit/history triggers, search indexing and
  scheduled jobs. Do not omit them because they are outside Java classes.
* Validate conversion with representative, approved data: row/key/relationship
  reconciliation, calculations, histories, query outcomes and recovery rehearsal.
  Protect personal data and secrets; do not copy production data into fixtures.
* Use a representative relational environment for persistence behavior. In-memory
  EF tests do not establish relational parity, and local SQL Server alone does
  not prove SQL MI-specific behavior. Record SQL MI environment/revision evidence
  for checks that depend on the managed service.

## Definition of done

* All applicable feature components and linked behavior exist on disk, without
  placeholder handlers, fake persistence, or a pending UI for a UI feature.
* Backend and frontend validation agree with the evidenced rules. API contracts,
  resource authorization and failure/partial-failure paths have executable checks.
* Mandatory lint, formatter, analyzer and build/type-check commands pass on the
  final code, named parity tests exist and pass, and the matrix points to actual
  files and runner evidence.
* Applicable C# formatter, analyzer and manual review results are recorded
  separately from parity evidence; unavailable or unexecuted checks remain open.
* Database-dependent behavior has evidence appropriate to its mapping and target;
  missing conversion evidence remains an explicit block, not a claimed pass.
* Accepted engineering requirements have separate verification evidence. Legacy
  parity alone does not establish architecture, accessibility or operational compliance.
* Intentional behavior changes have explicit approval and tests for the approved
  behavior. Resolve conflicts with accepted security requirements rather than
  silently reproducing unsafe legacy behavior or weakening assertions.

## Troubleshooting

* If no supported Angular release satisfies the profile's TypeScript constraint,
  report the conflict and stop scaffolding. Do not select an unsupported major.
* If the source depends on unavailable Oracle/report/vendor/runtime behavior,
  record the missing evidence and stop only dependent implementation.
* If SQL MI, an identity registration or a vendor sandbox is unavailable, retain
  honest parity status and coordinate with its owner; do not provision by default.
* If an existing scaffold conflicts with the profile, report the affected boundary
  before replacing files. Never overwrite another contributor's work.

## Resources

* [Mapping cookbook](reference/mapping-cookbook.md).
* [Project scaffold](reference/project-scaffold.md).
* [Angular version compatibility](https://angular.dev/reference/versions).
* [EF Core SQL Server provider](https://learn.microsoft.com/en-us/ef/core/providers/sql-server/).
* [EF Core testing strategy](https://learn.microsoft.com/en-us/ef/core/testing/choosing-a-testing-strategy).
* [SQL MI overview](https://learn.microsoft.com/en-us/azure/azure-sql/managed-instance/sql-managed-instance-paas-overview?view=azuresql).
