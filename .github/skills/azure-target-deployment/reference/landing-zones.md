# Landing zone — Bicep module checklist

Modules to author (or let `azure-prepare` scaffold, then specialize). Each maps
to one or more `INT-###` records. Keep names parameterized per environment.

## Core compute & edge

- [ ] **App Service plan + App Service (Linux)** — .NET 10; system-assigned MI;
      `appsettings` from App Configuration / Key Vault refs; health check path.
      (Alt: Container Apps environment + app.)
- [ ] **Front Door + WAF** — HTTPS only, HSTS, managed rule set; origin = App
      Service; remediates legacy HTTP/MicrosoftAjax findings.
- [ ] **(Option B) Static Web App** — host React build; link API backend.

## Data

- [ ] **Azure SQL Database** — Entra-only auth; MI as DB user; TDE on; private
      endpoint. Preserve schema + stored procs (deploy via DACPAC/migration).
- [ ] **Storage account (Blob)** — attachments container; lifecycle → Cool/Archive;
      private endpoint; `Storage Blob Data Contributor` to compute MI.
- [ ] **Azure Cache for Redis** — replaces in-memory cache/session.

## Identity & secrets

- [ ] **Entra ID app registration** — API (expose scopes/app roles) + SPA redirect
      URIs; app roles mirror legacy roles (e.g. User, Approver,
      Administrator). Use `entra-app-registration`.
- [ ] **Key Vault** — secrets/keys; `Key Vault Secrets User` to compute MI;
      private endpoint. Replaces bespoke AES + hard-coded strings.

## Integration

- [ ] **Communication Services + Email domain** — replaces SMTP; grant compute MI.
- [ ] **Functions (timer)** or **Container Apps job** — reminder jobs replacing
      SQL Agent (`Process*Reminder*` procs); reuse API handlers.
- [ ] **(Reports)** Power BI Embedded workspace/capacity, or paginated report
      service — decision pending; keep report procs on Azure SQL.

## Observability & security

- [ ] **Log Analytics workspace + Application Insights** — OTel ingestion.
- [ ] **Private Endpoints + Private DNS** — SQL, Storage, Key Vault, Redis.
- [ ] **Defender for Cloud** — baseline on App Service + SQL.

## RBAC (via azure-rbac)

| Identity | Role | Scope |
|---|---|---|
| App Service MI | `Storage Blob Data Contributor` | Storage account |
| App Service MI | `Key Vault Secrets User` | Key Vault |
| App Service MI | SQL `db_datareader`/`db_datawriter` (Entra) | SQL DB |
| App Service MI | ACS access role | Communication Services |
| Functions MI | same SQL + email roles as needed | scoped |

## Environments

Mirror the legacy parameter sets `dev` / `test` / `uat` / `prod` (was
`SetParameters.<Env>.xml`) as azd environments / Bicep
parameter files, each with required reviewers on prod.

## Hand-off

After authoring: `azure-validate` (what-if + RBAC + MI) → `azure-deploy`
(`azd up`). Then update the parity matrix `azure`/`shared` entries with the IaC
paths as `modern_artifact` and the smoke tests as `parity_test`.
