# .NET Azure service bindings

Read only sections relevant to selected services. The target package and
application decisions choose providers; these patterns do not mandate additional
resources, packages or service replacements. Confirm current SDK APIs and
compatible package versions before implementation, using existing dependency
manifests and lockfiles.

## Service credentials

Reuse the approved per-service authentication and client registrations. Resolve
the credential source separately from the downstream authentication method.
Managed identity used to retrieve a storage connection string from Key Vault
does not make the subsequent storage calls managed-identity-authenticated.
Do not replace an approved connection string with identity authentication
without authorization; surface conflicts with target security requirements.

For identity-authenticated local access to development Azure, use an authorized
developer identity supported by Azure Identity. A local debugger does not
normally have the deployed workload's managed identity. For selected
connection-string authentication, use approved private configuration instead.

Where deployed identity authentication is selected, use the intended
managed/workload identity, including a user-assigned identity identifier if
required. Constrain credential selection so a deployed app cannot silently
authenticate as a developer or an unintended service principal. Validate the
selected data-plane authorization separately from resource-management access.
Keep connection strings, tokens and subscription keys out of source, browser
configuration, logs and client responses.

Follow current Microsoft guidance for
[developer authentication](https://learn.microsoft.com/en-us/dotnet/azure/sdk/authentication/local-development-dev-accounts)
and [managed identity](https://learn.microsoft.com/en-us/dotnet/azure/sdk/authentication/system-assigned-managed-identity).
Identity creation and role grants belong to the resource owner.

## Blob Storage

Where Blob is the approved destination, implement the existing storage interface
using the Azure Blob SDK. Follow the selected authentication method:

* For an approved storage connection string, reuse a
  `BlobServiceClient(connectionString)` supplied through server-side
  configuration, optionally resolved by an App Service Key Vault reference.
  Do not add `Azure.Identity`, a token credential or storage data-plane RBAC
  solely for this client. Key Vault identity permissions remain separate.
* For selected managed identity, use the approved service endpoint and identity
  credential. This is a different binding, not a fallback for invalid keys.

See the supported
[BlobServiceClient constructors](https://learn.microsoft.com/en-us/dotnet/api/azure.storage.blobs.blobserviceclient.-ctor?view=azure-dotnet).
Validate required settings without exposing credentials. Confirm that account
policy permits the selected authentication and that networking allows access;
report unmet prerequisites rather than enabling keys or broadening access.

Prefer the same adapter against
[Azurite](https://learn.microsoft.com/en-us/azure/storage/common/storage-use-azurite)
for supported local operations, with explicitly local endpoint/authentication
settings. Azurite does not emulate Azure Files or all Azure behavior.

Preserve ownership checks, safe object naming, upload limits, content metadata,
streaming/download contracts, cancellation and deletion semantics. Keep
containers private; direct browser access or SAS issuance requires an approved
access design. Do not translate local filesystem locks into assumed
cross-instance coordination; preserve required concurrency behavior using
supported conditional operations where appropriate.

Check database/blob partial failure, orphan cleanup and retry behavior for the
selected workflow without implementing a background worker here. Container
creation is an infrastructure/bootstrap prerequisite unless separately
authorized. Use only disposable, authorized objects for cloud write tests.

## Application Insights

Identify the selected collection mode before adding packages.
[App Service autoinstrumentation](https://learn.microsoft.com/en-us/azure/app-service/monitor-app-service#application-insights)
can collect requests, supported dependencies, exceptions and correlation
without an application SDK. Verify runtime support, agent settings and actual
telemetry arrival; a connection string alone does not activate collection.
Separate this technical baseline from structured application logs, business
events and browser coverage that require their own configuration or code.
Check framework-specific suppression of handled-exception diagnostics rather
than assuming every error response produces exception telemetry.

When code-based instrumentation is required, use an OpenTelemetry distribution
with Azure Monitor export to Application Insights. For new .NET instrumentation,
select the supported Microsoft OpenTelemetry Distro package and version using current
[Application Insights instrumentation guidance](https://learn.microsoft.com/en-us/azure/azure-monitor/app/opentelemetry-enable?tabs=aspnetcore).
Reuse an existing supported Azure Monitor OpenTelemetry Distro where present;
register only one distribution. Do not introduce the classic Application
Insights SDK or replace the distribution with a hand-assembled exporter stack.

Inspect existing Serilog, logging providers and SDK/agent instrumentation before
changing registration. Preserve the approved Serilog logging stack and use a
compatible logging integration to feed the selected distribution. Avoid parallel
direct Application Insights sinks or overlapping instrumentation that duplicates
logs, requests, dependencies or exceptions. Verify structured log export rather
than assuming tracing setup also captures Serilog events.

Preserve structured properties and correlation across incoming requests,
outbound HTTP and persistence. Exclude credentials, tokens, payment details,
document content and sensitive personal data. Apply approved sampling and
retention expectations; resource retention configuration is an external
prerequisite. When Azure verification is authorized, check a representative
structured log and correlated request/dependency traces in the intended
development Application Insights resource, including duplicate detection.

Keep console/local telemetry available without an Azure exporter or connection
setting in the cloud-independent profile. Enable cloud export explicitly for
development Azure or deployed execution. For approved instrumentation-key-based
ingestion, use the resource's full `APPLICATIONINSIGHTS_CONNECTION_STRING`,
including its instrumentation key and endpoints, not a bare key in that setting.
See [connection strings](https://learn.microsoft.com/en-us/azure/azure-monitor/app/connection-strings).
Follow the selected collector's authentication model and resource ingestion
policy; Key Vault managed identity does not select telemetry authentication.
Report exporter diagnostics safely; never treat an emitted local log as
evidence of arrival in Application Insights.

## Key Vault and configuration

First determine how secrets reach the application:

* [App Service Key Vault references](https://learn.microsoft.com/en-us/azure/app-service/app-service-key-vault-references)
  let application code consume ordinary configuration settings. Do not add a
  second secret client or enumerate the vault for this arrangement.
* An approved Key Vault configuration provider loads secrets into application
  configuration; register it only for the selected Azure configuration.
* Direct SDK access is appropriate when the application must perform approved
  runtime secret/key/certificate operations beyond configuration consumption.

When managed identity is selected for App Service Key Vault references, the
platform retrieves the secrets; no application credential client is required.
A vault-name setting alone does not configure secret retrieval.

Preserve configuration precedence, required-setting validation and approved
refresh/rotation expectations. Use .NET user secrets or private environment
configuration for local debug. Missing Azure credentials must not force a
cloud-independent local launch to contact a vault. In Azure mode, missing or
unresolved required secrets must produce an explicit configuration failure,
not an empty/default value. Do not create vaults, secrets or access grants here.

## Azure SQL connectivity

Use the accepted SQL destination and existing persistence architecture. SQL
Managed Instance and Azure SQL Database are different targets; do not substitute
one for the other. Keep schema conversion, data migration and externally owned
databases outside this skill.

Use supported SqlClient authentication for the approved developer/deployed
identity. Prefer supported credential/token-refresh mechanisms over manually
cached access tokens. Confirm both network access and database authorization;
an Azure resource role alone does not establish database permissions.

Review encryption/certificate validation, pooling, timeouts, cancellation and
connection resilience. Retry only when transaction and external-side-effect
semantics permit it; adding a blanket retry around payment or lodgement can
duplicate work. Keep secrets out of connection-string logs.

An approved local SQL Server can exercise supported relational behavior without
Azure. It does not prove SQL MI-specific behavior, identity or networking.
Document unsupported differences, and keep service-specific checks open.
Application startup must not create cloud databases or apply schema migrations
without separate authorization.

## Existing APIM-backed HTTP services

Preserve the selected external service and contract. Reuse the application's
typed/named HTTP-client conventions, configurable endpoints and approved
authentication. Retrieve subscription keys server-side through the selected
configuration path; managed identity replaces them only where the API's
contract supports it.

Preserve timeouts, cancellation, error mapping, payment reconciliation and safe
retry/idempotency boundaries. Redact request/response secrets and sensitive
payloads. Unit tests or approved local simulators do not establish live APIM
connectivity. Do not provision another gateway because the application consumes
an existing one, or send financial writes during an unapproved smoke test.

## Identity, hosting and optional services

Change sign-in middleware, SPA token configuration, scopes or claims only within
the accepted identity design and authorized slice. Service-to-service managed
identity is separate from applicant/staff authentication. Preserve resource-level
authorization; development simulation must not become an Azure authentication
fallback.

For an approved host, implement only necessary application configuration, health
endpoints, trusted-proxy/CORS handling and shutdown behavior. Keep liveness
distinct from dependency readiness where applicable; health responses must not
expose secrets. No Function hosts, scheduled workers or deployment artifacts are
created by this skill.

Email, Service Bus, distributed caching and App Configuration are conditional
branches, not defaults. Implement them only after a recorded service selection,
with compatible service-specific guidance and an approved local test path. An
existing SMTP relay, Objective service or process-local cache is not permission
to introduce an Azure replacement. Do not add a cache solely for Azure readiness
or mistake temporary in-memory upload staging for durable shared storage.
