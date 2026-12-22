# Azure integration checklist extension

Use this extension inside the caller's existing feature migration or authorized
retrofit workflow. Copy applicable obligations into its existing checklist, or
create one project-level tracker if none exists. The instantiated tracker owns
results; this template never records application progress.

## Context to record

* Existing task, feature and integration references; do not invent registry IDs.
* Accepted target version, requirement IDs and decision/exception references.
* Modern code root, authorized writes and excluded operations.
* Per-service provider, authentication, credential source and local path.
* Shared foundation evidence reused by this slice and its tested revision.
* Approved Azure endpoints, operations, test data and resource owners.

## Extend the existing checkpoints

| Existing checkpoint | Azure obligations | Evidence needed before closing it |
| --- | --- | --- |
| Feature discovery and planning | Identify affected adapters, contracts, credentials, local dependencies and applicable target requirements. Resolve conflicting decisions before dependent changes. | Source/configuration locations, accepted bindings, explicit unresolved decisions and named owners. |
| Feature implementation | Build approved bindings with the feature's adapters. Keep SDKs outside business interfaces, reuse clients, preserve failure/transaction behavior and select providers explicitly. | Actual changed files and passing applicable build, formatting and quality gates. |
| Local feature verification | Exercise success, denied access, invalid configuration, cancellation, dependency failure, retries and partial failure where applicable. Exercise the approved local launch path. | Named passing tests, exact input boundaries, test counts, mocked layers and local prerequisites. |
| Approved Azure verification | Exercise the feature through its actual entry points against authorized resources. Verify selected credentials, network access, telemetry arrival/correlation and duplicate detection. | Operations, environment, actual authentication used, disposable-data cleanup and independently retained run evidence. |
| Feature handoff | Reconcile required checks, target requirements and existing parity obligations separately. Leave unavailable checks and external prerequisites open. | Tested revision/configuration, outcome summary, remaining blockers and owner handoff. |

Shared configuration, storage clients and telemetry registration are foundation
tasks, not tasks to repeat for every feature. Reuse their evidence only while
the relevant code, configuration and assertions remain applicable. Rerun affected
checks after a change; a passing foundation does not prove a feature's behavior.

## Results and evidence

Use local checklist identifiers, such as `AZ-001`, only to locate checks.
They are not legacy inventory IDs, parity statuses or new target requirements.

| Result | Meaning |
| --- | --- |
| Not run | Required evidence has not been produced, even if code exists. |
| Pass | The stated criterion is met with linked evidence for the relevant revision and configuration. |
| Fail | The criterion was checked and did not pass. |
| Blocked | A named decision, permission, resource or other prerequisite prevents the check. |
| Not applicable | A recorded scope decision justifies exclusion; approval is required where it changes an accepted requirement. |

For each executed check, record its ID, timestamp, executor, revision and dirty
file identity, changed artifacts, environment/configuration identity, command or
manual procedure, tool versions, exit code, test counts, result and evidence
location. Record actual authentication and exercised/mocked layers without
secrets. Distinguish local evidence, developer access and deployed execution.

Report Pass counts separately for local and Azure obligations, with Fail,
Blocked, Not run and justified Not applicable counts. Do not equate code written,
package presence, mocks or an agent's assertion with Azure verification.
All applicable checks must pass before claiming this slice's Azure readiness.
Missing required checks or delivery prerequisites remain release blockers.

Keep target engineering evidence separate from legacy parity. Follow the
parity owner's existing workflow before changing any registry or matrix status.
Loading this template does not authorize implementation, Azure operations,
provisioning, deployment or new services such as a cache.
