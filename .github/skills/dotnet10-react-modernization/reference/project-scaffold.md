s# Project scaffold — .NET 10 API + React/Tailwind/shadcn

Exact setup commands and dependency lists. The whole modern app is created inside
**one consolidated folder**, `<App>.Modern`, where
`<App>` is the application name. Backend (`api/`), frontend (`web/`), and tests
(`tests/`) are siblings inside it — never split at the workspace root. Run the
first command from the workspace root, then everything else from inside the
folder.

```bash
APP="<App>.Modern"                       # replace <App>; the single consolidated app folder
mkdir -p "$APP" && cd "$APP"
```

## Backend (.NET 10 Web API)

Run from inside `$APP`:

```bash
mkdir -p api tests
dotnet new sln -n "$APP"                 # .NET 10 emits the SLNX (XML) solution format, inside the folder
dotnet new webapi -n Api -o api --use-minimal-apis
dotnet new xunit -n Api.Tests -o tests/Api.Tests
dotnet sln add api tests/Api.Tests
```

Packages (Api) — use the .NET 10 noun-first CLI (`dotnet package add`):

```bash
cd api
dotnet package add Microsoft.AspNetCore.OpenApi          # built-in OpenAPI document (no Swashbuckle)
dotnet package add Microsoft.EntityFrameworkCore.SqlServer
dotnet package add Microsoft.EntityFrameworkCore.Design
dotnet package add FluentValidation.AspNetCore
dotnet package add Microsoft.Identity.Web                 # Entra ID bearer auth
dotnet package add Azure.Identity                         # managed identity (DefaultAzureCredential)
dotnet package add Azure.Communication.Email              # ACS email (azure track binding)
dotnet package add Azure.Storage.Blobs                    # attachments
dotnet package add Microsoft.Extensions.Caching.StackExchangeRedis
dotnet package add OpenTelemetry.Extensions.Hosting
dotnet package add Azure.Monitor.OpenTelemetry.AspNetCore
```

Packages (Api.Tests):

```bash
cd ../tests/Api.Tests
dotnet package add Microsoft.AspNetCore.Mvc.Testing
dotnet package add Microsoft.EntityFrameworkCore.InMemory
dotnet package add FluentAssertions
```

Notes:
- Target framework `net10.0`; `net10.0` defaults to **C# 14** — no explicit
  `<LangVersion>` needed. Confirm the legacy `<TargetFramework>` first (see
  assessment open questions) but the target is fixed at .NET 10.
- Use `DefaultAzureCredential` for SQL (Managed Identity) — no inline connection
  string secrets.
- Don't add framework-provided packages — .NET 10 prunes them from `deps.json`
  (e.g. `System.Linq.AsyncEnumerable` now ships in the shared framework).
- Every `dotnet package add` must include a version or pin via
  `Directory.Packages.props`; a versionless `PackageReference` now errors.
- To run tests on **Microsoft.Testing.Platform** (the .NET 10 `dotnet test`
  runner), add a `global.json` **inside `$APP`**:

  ```json
  { "test": { "runner": "Microsoft.Testing.Platform" } }
  ```

## Frontend (React + Vite + TS + Tailwind + shadcn/ui)

Run from inside `$APP` so `web/` is a sibling of `api/`:

```bash
npm create vite@latest web -- --template react-ts
cd web
npm install
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
npm install @tanstack/react-query @tanstack/react-table react-router-dom \
            react-hook-form zod @hookform/resolvers
# shadcn/ui
npx shadcn@latest init
npx shadcn@latest add button dialog form input select table tabs toast
```

Tailwind `content` globs must include `./index.html` and `./src/**/*.{ts,tsx}`.

## E2E (Playwright)

Run from inside `$APP`:

```bash
mkdir -p tests/web-e2e && cd tests/web-e2e
npm init -y
npm install -D @playwright/test
npx playwright install --with-deps
```

## Resulting layout

```
<App>.Modern/
  <App>.Modern.slnx
  global.json
  api/            # .NET 10 Web API
  web/            # React + Vite + TS + Tailwind + shadcn/ui
  tests/
    Api.Tests/    # xUnit
    web-e2e/      # Playwright
```

## Wire-up checklist

- [ ] API: EF Core `DbContext` registered; connection via `DefaultAzureCredential`.
- [ ] API: Entra ID bearer auth + per-role authorization policies.
- [ ] API: FluentValidation + `ProblemDetails` for 400s.
- [ ] API: `AddOpenApi()` + `MapOpenApi()` (built-in OpenAPI document).
- [ ] API: `JsonSerializerOptions.Strict` (or `AllowDuplicateProperties = false`).
- [ ] API: OpenTelemetry → Azure Monitor exporter.
- [ ] web: react-query client provider at the app root.
- [ ] web: typed API client generated from / aligned to the API's OpenAPI document.
- [ ] web: auth via MSAL (`@azure/msal-react`) against the same Entra app.
- [ ] tests: `WebApplicationFactory` fixture with role-impersonation helper.
- [ ] container (if Container Apps): publish via `dotnet publish /t:PublishContainer`;
      set `<ContainerImageFormat>` (`Docker` or `OCI`) explicitly.
