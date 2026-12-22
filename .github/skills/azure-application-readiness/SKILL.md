---
name: azure-application-readiness
description: "Make .NET application integrations Azure-ready during feature migration or scoped retrofits, with explicit local development. Covers approved storage, telemetry, secrets, credentials, SQL and HTTP clients. Not provisioning or Functions."
---

# Azure application readiness

## Overview

Implement application-side bindings to approved Azure services while preserving
local build and debug workflows. Use alongside the selected modernization skill,
not as a replacement migration path or a mandatory post-migration phase. A
separately authorized retrofit can apply the same checks to existing code.

The accepted target package determines service choices and engineering
requirements. Legacy source and approved differences determine behavior. This
skill supplies .NET integration guidance; it does not select replacement
services, change the target profile or establish business requirements.

Include storage, Application Insights, Key Vault, service credentials, Azure SQL
connectivity and existing APIM-backed HTTP integrations only where selected.
Retain approved autoinstrumentation where adequate; use an OpenTelemetry
distribution when code-based telemetry instrumentation is required.
Identity and hosting changes must stay within the authorized integration scope.
Keep resource provisioning, IaC, deployments, pipelines, database/schema
conversion, Azure Functions and scheduled/background workers outside this skill.
Report linked out-of-scope work without treating it as completed or unnecessary.

## Prerequisites

* Obtain the caller's resolved input manifest, accepted target and applicable
  supporting documents, selected features/integrations, modern code root and
  write boundaries. Reuse accepted decisions; ask about missing choices before
  dependent changes. A service mentioned in an example or existing IaC is not
  sufficient evidence that every integration should use it.
* Follow applicable target architecture, security, coding and quality standards.
  Read selected integration guidance through the target's standards index.
  Reject incompatible defaults, including a different frontend or SQL service.
* Confirm implementation authorization separately from target acceptance.
  Loading this skill does not authorize Azure access, writes or provisioning.
* When assessment/parity records are involved, load and use
  `modernization-parity-check` before updating them. It owns IDs, evidence and
  status transitions. If unavailable, stop work that depends on those updates.
* Use the repository's pinned .NET tooling and existing test runners on the host
  platform. Confirm local database/emulator prerequisites for the selected path.
  Do not install tools, add packages or start services merely by loading this
  skill. Restore/install dependencies only for an authorized implementation need.
* Azure resources are not prerequisites for compilation or cloud-independent
  tests. Real-service verification requires approved endpoints, access and test
  data; missing resources remain explicit verification dependencies.

## Quick start

1. Establish the binding for every in-scope integration: legacy behavior,
   accepted target/decision reference, existing adapter, authentication method,
   credential source, required settings and local-development path. Resolve
   authentication separately per service; Key Vault managed identity does not
   imply Blob managed identity. Confirm the telemetry collection mode before
   adding an SDK. Distinguish confirmed, retained and unresolved services.
   Stop only affected changes when a binding is unconfirmed; do not replace an
   existing approved target with a recommendation.
   Extend the caller's existing feature tasks and checkpoints with applicable
   obligations from the [integration checklist](templates/integration-checklist.md).
   Track shared foundations once and reference them from each affected slice;
   do not introduce a mandatory final Azure phase or a competing status ledger.
2. Inspect current client registration, configuration, authentication and tests
   before editing. Classify each gap as code, configuration-only or an external
   prerequisite. Reuse the caller's current baseline or run the relevant
   baseline. Read only the applicable sections of the
   [.NET service guidance](reference/dotnet-services.md) and verify SDK APIs and
   supported versions against current official documentation.
3. Confirm explicit per-service local and Azure configurations using existing
   project options and launch conventions. Reuse approved development adapters.
   Record new emulator, local-provider or simulation choices in an authorized
   project decision/guidance location before relying on them. Do not copy
   project choices into this reusable skill.
4. Implement approved bindings while the feature's adapters are being built.
   Keep external SDKs in the architecture's adapter layer, business interfaces
   independent of Azure, and composition in the existing host registration.
   Reuse clients and helpers rather than adding a generic integration framework.
   Preserve authorization, contracts, transaction boundaries and failure
   behavior. Make configuration-only changes when no SDK change is needed.
5. Run the required quality gates and applicable local/integration tests after
   the final change. Update existing developer instructions with exact local
   prerequisites, launch/configuration steps and limitations, using placeholders
   rather than secret values. Return the evidence and remaining prerequisites
   through the caller's existing report and parity workflow. Update the same
   checklist at planning, implementation and verification checkpoints.

## Local development and Azure execution

Select dependencies explicitly, not by whether an Azure request happens to
succeed. Running the application locally does not imply Azure-free execution.
Use existing configuration conventions; a new global mode or routing framework
is not required.

| Execution path | Dependency selection | Evidence boundary |
| --- | --- | --- |
| Cloud-independent local debug | Approved emulators/local providers, local secrets and console telemetry; development/test-only simulations where separately authorized | Demonstrates only the exercised local behavior |
| Local debug with development Azure | Selected development endpoints and approved credentials, including developer identity or a selected connection string | Demonstrates the accessed resources and operations, not deployed managed identity |
| Deployed Azure | Approved endpoints and per-service authentication, including selected managed/workload identity or connection-string credentials | Requires evidence for the deployed configuration, credentials and permissions |

* Keep restore, build and cloud-independent test paths free of live Azure
  authentication, secret retrieval and resource creation. The local launch path
  must not require unselected cloud configuration providers or exporters.
  Required local emulators/databases can still be prerequisites.
* Validate settings for the selected providers. A configured Azure dependency
  with invalid settings or failed access must surface an actionable failure;
  never fall back to local files, simulated data or a different identity.
* Limit simulation, emulator credentials and local-only adapters to explicit
  Development/Test selection. Reject those selections in deployed environments.
  Preserve existing environment and endpoint protections.
* Keep local secrets outside tracked files and browser configuration. Restrict
  cloud tests to authorized development resources and disposable data. Report
  required permissions and networking to their owner rather than granting them.
* If no adequate local equivalent exists, document the affected operation as
  unavailable or use an explicitly approved test double. Keep that gap visible;
  a development substitute is not production functionality or parity evidence.

## Verification and handoff

Verify the requirement, not package presence. For each changed integration:

1. Run the applicable target quality gates and tests through real application
   entry points and adapters. Cover relevant success, denied access, invalid
   configuration, cancellation and dependency-failure paths. Check duplicate
   side effects and partial failure where the workflow can retry.
2. Exercise the documented cloud-independent launch path without Azure
   credentials/resources where authorized and feasible. Record required local
   services and any checks not executed. Confirm that missing Azure configuration
   does not activate cloud clients or secret providers on this path.
3. Run real Azure checks only with approval for their actual operations. A local
   emulator cannot verify Azure permissions, network restrictions or deployed
   credentials. Do not claim managed-identity verification from developer or
   key-based access. Check telemetry arrival and correlation when claiming
   Application Insights integration.
4. Report each selected service's decision reference, changed code/configuration,
   authentication method and credential source without values, local path,
   real-service checks and exact remaining prerequisites. Include safe commands,
   tool versions, exit codes and revision/working-tree evidence through the
   caller's established reporting format.

Distinguish locally tested code from real-service verification in the report;
these are evidence descriptions, not new parity statuses. Retain the existing
quality and parity gates: missing, failed, mocked or unexecuted required checks
cannot establish feature completion, Azure verification or sign-off. An initial
retrofit pass does not authorize later feature or target changes.

## Troubleshooting

* If a service replacement is undecided, return the affected integration and
  decision needed. Continue only independent, authorized work.
* If local startup contacts Azure unexpectedly, inspect provider registration,
  configuration loading and exporters. Correct selection rather than catching
  authentication errors and substituting success.
* If Azure access fails, separate invalid configuration, credentials, data-plane
  permissions and network reachability. Report evidence without exposing tokens,
  secrets or sensitive payloads; do not broaden permissions or disable TLS.
* If a cloud resource is missing, provide its required capability and owner
  handoff. Keep the approved local path usable and cloud verification open.
