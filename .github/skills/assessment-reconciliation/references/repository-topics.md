---
description: "Repository assessment topics mapped to the six consolidated evidence dimensions."
---

# Repository assessment topics

Inspect all in-scope repository roots before recommending change. Entire-repository
scope does not imply every file was inspected or every runtime behaviour verified.
For every topic below, record components, files/inputs inspected, coverage status,
findings/evidence IDs, sampling, exclusions and what cannot be determined.
Keep this checklist in the reconciliation report and connect findings to JSON
dimensions. These topics supplement, not replace, per-tool coverage records.

| Topic | Dimensions | Evidence to inspect |
|-------|------------|---------------------|
| Current architecture | architecture-integrations | Entry points, modules, boundaries, call/data flows |
| Languages/frameworks/runtimes/versions | runtime-support | Source, project manifests, runtime pins and support references |
| Build and dependency management | runtime-support; dependency-vulnerabilities; maintainability-modernisation | Build files, manifests, lockfiles, toolchain configuration |
| External dependencies/integrations | architecture-integrations | Client libraries, endpoints, contracts, scheduled processes |
| Databases/data access | architecture-integrations | Schemas, migrations, queries, ORM and transaction patterns |
| Authentication/authorisation | code-security; architecture-integrations | Identity middleware, policies, roles and trust boundaries |
| Configuration/secrets management | code-security; deployment-cloud-readiness | Configuration loaders and secret references; never reproduce secret values |
| Deployment/hosting | deployment-cloud-readiness | Infrastructure, release configuration, platform/runtime assumptions |
| Containerisation | deployment-cloud-readiness | Dockerfiles, container manifests, volumes and networking |
| CI/CD | deployment-cloud-readiness; maintainability-modernisation | Workflows, gates, artifact promotion and release controls |
| Observability/monitoring | deployment-cloud-readiness | Logging, tracing, metrics, health checks and alert configuration |
| Testing strategy/coverage | maintainability-modernisation | Test projects, types, configuration and existing coverage reports |
| Security/compliance risks | code-security; dependency-vulnerabilities | Existing scanner evidence, controls, authoritative requirements if supplied |
| Maintainability/technical debt | maintainability-modernisation | Coupling, obsolete APIs, duplication and complexity evidence |
| Cloud readiness | deployment-cloud-readiness; architecture-integrations | State, files, identity, networking, resilience and operational assumptions |
| Modernisation blockers | Relevant dimensions above | Platform constraints, data compatibility, external dependencies and unsupported technology |
| Exposure and trust boundary | code-security; deployment-cloud-readiness | Authentication modes, bindings/host names, anonymous endpoints, CORS, outbound third parties; infer internal/public/mixed and mark for agency confirmation |
| Personal and sensitive data | code-security; architecture-integrations | Schema columns, DTOs, documents, logs and payloads holding names, birth dates, addresses, contact details, identifiers, photos, criminal/health/children data; never copy values |
| Lifecycle and support status | runtime-support; dependency-vulnerabilities | Versions per runtime/framework/product, with support end dates from official lifecycle sources only |
| Skills and technology currency | maintainability-modernisation | Legacy or niche technologies whose skills may be scarce; an inference for agency confirmation, never a market claim |

No pipeline file does not prove no deployment process exists. No coverage report
means test coverage is unknown, not zero. Code/configuration alone cannot establish
production latency, deployment state, actual alerting, business criticality or policy
compliance. Do not execute application code or scanners to close these gaps; report
further evidence needs. Business workflows and domain behaviour may need external
confirmation even when their technical paths are visible.
