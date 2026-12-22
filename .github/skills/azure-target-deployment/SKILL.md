---
name: azure-target-deployment
description: "Map a modernized .NET 10 API + React app and its legacy integrations onto a Microsoft Azure target architecture, then prepare Infrastructure-as-Code (Bicep) and azd config for deployment. Translates each INT-### integration to an Azure service (LDAP→Entra ID, SMTP→Communication Services Email, SQL→Azure SQL, files→Blob, cache→Redis, jobs→Functions/Container Apps jobs, reports→Power BI/paginated), produces the landing pattern (App Service or Container Apps behind Front Door+WAF, Key Vault, App Insights, managed identity), and updates the parity matrix for azure-track items. Hands execution to the azure-prepare/azure-deploy skills. NOT for porting app code (use dotnet10-react-modernization)."
---

# Azure target deployment

Track 2. Take the integrations and runtime needs surfaced by the assessment and
land them on Azure: choose services, author IaC, and prepare deployment — without
writing the application's feature code (that's Track 1).

Read `.github/instructions/modernization.instructions.md`. Consume
`assessment/registry/integrations.yaml` (the `INT-###` records with their
`target_hint`) and the parity matrix `azure`/`shared` entries.

This skill plans and prepares; it delegates **execution** to the user-level
`azure-prepare` (scaffold infra/azure.yaml) and `azure-deploy` (run azd/bicep)
skills, and `azure-validate` for preflight.

## Integration → Azure service mapping

| `INT` type / legacy | Azure target | Binding in app |
|---|---|---|
| LDAP/AD auth, membership/role providers | **Microsoft Entra ID** (OIDC/OAuth2) + app roles | `Microsoft.Identity.Web` (API), MSAL (React) |
| SMTP `System.Net.Mail` | **Azure Communication Services Email** | `Azure.Communication.Email` via `IEmailSender` |
| SQL Server + stored procs | **Azure SQL Database** (Managed Identity) | EF Core + `DefaultAzureCredential` |
| File system / attachments | **Azure Blob Storage** | `Azure.Storage.Blobs` via `IBlobStore` |
| In-memory cache / session | **Azure Cache for Redis** | `IDistributedCache` (StackExchangeRedis) |
| SQL Agent reminder jobs | **Azure Functions (timer)** or **Container Apps job** | isolated worker calling the same handlers |
| SSRS reports / ReportViewer | **Power BI Embedded** or **paginated reports**; keep procs on Azure SQL | server-side render or embed |
| Bespoke AES / secrets | **Azure Key Vault** (+ Managed HSM if needed) | `Azure.Security.KeyVault` + MI |
| log4net | **Application Insights** via OpenTelemetry | `Azure.Monitor.OpenTelemetry` |

## Landing pattern

Default recommended pattern (from the modernization analysis report):

```
Front Door + WAF  →  App Service (Linux)  ──┐
   (HTTPS/HSTS)        ASP.NET Core .NET 10  │ Managed Identity
                       hosts API (+ serves    ├─→ Azure SQL Database
                       React static build)    ├─→ Blob Storage (attachments)
                                              ├─→ Cache for Redis
                                              ├─→ Key Vault (secrets/keys)
                                              ├─→ Entra ID (OIDC)
                                              ├─→ Communication Services (email)
                                              └─→ App Insights (OTel)
Functions (timer)  →  reminder jobs  →  Azure SQL
Private Endpoints on SQL / Storage / Key Vault.
```

Frontend hosting choice:
- **Option A (default):** API on App Service also serves the built React SPA
  (single origin, simplest auth).
- **Option B:** React on **Azure Static Web Apps**, API on App Service/Container
  Apps (separate origins → configure CORS + SWA linked API).

Compute alternative: **Azure Container Apps** if a containerized, scale-to-zero
or multi-service topology is preferred. Confirm A vs Container Apps with the user
before authoring IaC.

## Procedure

1. **Read** the `azure`/`shared` parity entries and every `INT` record. Build the
   service list from the mapping table above; flag any `INT` with no clear target
   as an open question.
2. **Choose** the landing pattern (App Service vs Container Apps; SPA hosting A/B)
   — recommend, then confirm.
3. **Author IaC** — delegate to `azure-prepare` to scaffold `infra/` Bicep +
   `azure.yaml`, then specialize: SQL with Entra-only auth + MI, Blob, Redis,
   Key Vault, Entra app registration, ACS Email, App Insights, Front Door + WAF,
   Private Endpoints. Parameterize per environment (`dev`/`test`/`uat`/`prod`,
   mirroring the legacy `SetParameters.*.xml` set).
4. **Wire identity** — system-assigned Managed Identity on compute; role
   assignments (use `azure-rbac`): SQL DB Contributor/db role, Storage Blob Data
   Contributor, Key Vault Secrets User, ACS access. No secrets in config.
5. **Reminder jobs** — scaffold the Functions timer (or Container Apps job) that
   reuses the API's handlers to replace the SQL Agent jobs.
6. **Validate** — run `azure-validate` (what-if, RBAC, MI permissions).
7. **Deploy** — hand to `azure-deploy` (`azd up` / `terraform apply`).
8. **Parity** — for each `INT` landed, attach the IaC/binding as
   `modern_artifact`, add a smoke/contract parity test, advance status via
   `modernization-parity-check`. Auth (`shared`) is `Verified` jointly with the
   code track.

## Conventions

- Entra-only auth on Azure SQL; never ship SQL logins/connection-string secrets.
- Everything secret lives in Key Vault, referenced via Managed Identity.
- Region per data-residency direction (e.g. `australiaeast`; confirm).
- Keep stored procedures on Azure SQL — they are not rewritten by this track.

## Resources

- `reference/landing-zones.md` — Bicep module checklist + per-service config notes.
- Delegates to user skills: `azure-prepare`, `azure-deploy`, `azure-validate`,
  `azure-rbac`, `entra-app-registration`.
