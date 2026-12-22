# Project scaffold: .NET 10 API and Angular

This is a recipe for a later authorized implementation, not instructions to
generate an application while authoring this skill. Do not execute it until the
required decisions are recorded. Reuse a compatible existing application.

## Decision gate

Confirm the output root, solution name, module ownership and project structure.
For accepted Clean Architecture, Domain has no ASP.NET Core or EF references;
Application depends on Domain; Infrastructure implements Application ports; API
composes Application and Infrastructure. Maven module count does not determine
the number of .NET projects or services.

Resolve and record exact compatible versions before any restore/install:

* .NET 10 SDK and compatible EF Core 10, API testing and identity packages.
* Supported Angular CLI/framework, Node.js, TypeScript, RxJS, Material and MSAL.
* Logging, telemetry, browser-test runner and repository-approved analyzers.
* Supported test runner configuration. Do not switch to Microsoft.Testing.Platform
  without ensuring every test SDK/adapter and command is compatible.

Use the [Angular compatibility matrix](https://angular.dev/reference/versions).
The selected profile may restrict TypeScript independently of Angular's minimum.
Do not default to `latest` or relax the profile to make installation succeed.

## Confirmed output layout

Use the selected input manifest's `output_root` and `output_layout` when present.
Resolve `$ModernRoot` to an absolute path relative to the manifest directory,
and populate `$OutputLayout` with the validated layout mapping. This recipe
requires `solution`, `frontend`, `domain`, `application`, `infrastructure`, `api`
and `api_tests`. Without a mapping, confirm equivalent values explicitly before
using the recipe; the illustration is not a set of defaults.

Layout values are relative to `$ModernRoot`, not the manifest directory. Validate
that paths stay beneath the root and component directories are distinct. Use a
confirmed `.slnx` solution filename. Each .NET directory's final segment is the
new project name, `.csproj` basename and initial root namespace. Do not append an
extra source or test directory. Confirm a valid Angular project/package name
separately; the frontend directory may have different spelling or capitalization.

Reuse compatible existing projects. If existing code uses a different layout,
report the conflict and resolve reuse or separately authorized relocation first.
Do not run the creation commands to generate a second application alongside it,
rename existing namespaces, or overwrite files.

### Illustrative layout

```text
<ConfirmedModernRoot>\
  <ConfirmedSolution>.slnx
  global.json
  .editorconfig
  Directory.Build.props
  <AppName>.Domain\
  <AppName>.Application\
  <AppName>.Infrastructure\
  <AppName>.Api\
  <AppName>.Api.Test\
  <FrontendDirectory>\
```

`<AppName>` and `<FrontendDirectory>` are placeholders, not naming requirements.
The mapping controls actual paths, including any explicitly confirmed nesting.
Keep shared .NET configuration at the output root so all projects, including
tests, inherit it. Add central package, feed and tool configuration only when
required by the accepted policy. Reuse the approved browser-test location;
this illustration does not require another end-to-end test directory.

Initialize these path variables once per shell, including when validating an
existing compatible application. This block does not create or move files:

```powershell
$ErrorActionPreference = 'Stop'
$SolutionPath = Join-Path -Path $ModernRoot -ChildPath $OutputLayout.solution
$SolutionName = [System.IO.Path]::GetFileNameWithoutExtension($SolutionPath)
$SolutionDirectory = Split-Path -Path $SolutionPath -Parent
$FrontendRoot = Join-Path -Path $ModernRoot -ChildPath $OutputLayout.frontend
$Projects = @{}
foreach ($Role in @('domain', 'application', 'infrastructure', 'api', 'api_tests')) {
    $Directory = Join-Path -Path $ModernRoot -ChildPath $OutputLayout[$Role]
    $Name = Split-Path -Path $Directory -Leaf
    $Projects[$Role] = @{
        Directory = $Directory
        Name = $Name
        File = Join-Path -Path $Directory -ChildPath "$Name.csproj"
    }
}
```

Keep workspace-relative artifact paths in the matrix, even though these command
variables use absolute paths.

## Backend recipe

Initialize the layout variables above and confirm `$DotnetSdkVersion`,
`$EfCoreVersion` and `$ApiTestingVersion`. These are recipe inputs, not defaults.
Verify the selected SDK is installed. The following creation commands are only
for an authorized new application in a new output root; reuse existing code
instead of replaying them against a populated destination. Run from the
workspace root:

```powershell
New-Item -ItemType Directory -Path $ModernRoot -ErrorAction Stop | Out-Null
Set-Location -LiteralPath $ModernRoot -ErrorAction Stop
dotnet new globaljson --sdk-version $DotnetSdkVersion --roll-forward disable
if ($LASTEXITCODE -ne 0) { throw 'SDK configuration failed.' }
dotnet new sln --name $SolutionName --output $SolutionDirectory --format slnx
if ($LASTEXITCODE -ne 0) { throw 'Solution creation failed.' }
dotnet new classlib --name $Projects.domain.Name --output $Projects.domain.Directory --framework net10.0
if ($LASTEXITCODE -ne 0) { throw 'Domain project creation failed.' }
dotnet new classlib --name $Projects.application.Name --output $Projects.application.Directory --framework net10.0
if ($LASTEXITCODE -ne 0) { throw 'Application project creation failed.' }
dotnet new classlib --name $Projects.infrastructure.Name --output $Projects.infrastructure.Directory --framework net10.0
if ($LASTEXITCODE -ne 0) { throw 'Infrastructure project creation failed.' }
dotnet new webapi --name $Projects.api.Name --output $Projects.api.Directory --framework net10.0
if ($LASTEXITCODE -ne 0) { throw 'API project creation failed.' }
dotnet new xunit --name $Projects.api_tests.Name --output $Projects.api_tests.Directory --framework net10.0
if ($LASTEXITCODE -ne 0) { throw 'API test project creation failed.' }
dotnet sln $SolutionPath add $Projects.domain.File $Projects.application.File $Projects.infrastructure.File $Projects.api.File $Projects.api_tests.File
if ($LASTEXITCODE -ne 0) { throw 'Adding solution projects failed.' }
dotnet add $Projects.application.File reference $Projects.domain.File
if ($LASTEXITCODE -ne 0) { throw 'Application references failed.' }
dotnet add $Projects.infrastructure.File reference $Projects.application.File
if ($LASTEXITCODE -ne 0) { throw 'Infrastructure references failed.' }
dotnet add $Projects.api.File reference $Projects.application.File $Projects.infrastructure.File
if ($LASTEXITCODE -ne 0) { throw 'API references failed.' }
dotnet add $Projects.api_tests.File reference $Projects.api.File
if ($LASTEXITCODE -ne 0) { throw 'API test references failed.' }
dotnet add $Projects.infrastructure.File package Microsoft.EntityFrameworkCore.SqlServer --version $EfCoreVersion
if ($LASTEXITCODE -ne 0) { throw 'EF Core package setup failed.' }
dotnet add $Projects.api_tests.File package Microsoft.AspNetCore.Mvc.Testing --version $ApiTestingVersion
if ($LASTEXITCODE -ne 0) { throw 'API testing package setup failed.' }
```

The .NET 10 solution uses SLNX at the mapped solution path. Check each command's
exit code and stop on failure rather than continuing with an incomplete scaffold.
Shell syntax and path separators must be adapted for other platforms.
Use a supported stable SDK and set `sdk.allowPrerelease` to `false` in the
generated `global.json`. Require that exact SDK locally and in CI.

Add only profile-required packages with explicit versions or approved central
package management:

| Requirement | Package or configuration |
| --- | --- |
| SQL MI persistence | EF Core SQL Server provider; SQL MI connectivity/authentication configuration |
| API bearer identity | Compatible `Microsoft.Identity.Web` configuration and agreed scopes/policies |
| Logging | Compatible `Serilog.AspNetCore` configuration and redaction |
| Telemetry | Compatible Application Insights integration with approved correlation/redaction |
| OpenAPI | Supported ASP.NET Core OpenAPI generation and explicit DTOs |
| Server validation | Approved built-in or library validation and consistent Problem Details |

## C# standards and verification

Read the selected target's C# coding standards discovered during prerequisites,
and load any required C# guideline skill when writing or reviewing C#.
If it is unavailable, report the gap rather than claiming the review occurred.
Guideline prose is not itself an analyzer configuration: use each rule's full
context, resolve framework or target-standard conflicts, and record exceptions.
The upstream skill does not assign severity to each individual rule, so do not
assume every recommendation is an automatic build failure.

Once the SDK and package policy are confirmed:

* Enable nullable reference types and SDK-provided Roslyn analyzers during builds.
  Pin the approved .NET 10 analysis level rather than using `latest` or `preview`.
  Treat compiler/analyzer warnings as errors; report a failing baseline and
  handle only approved, narrowly scoped exceptions.
* Add a repository `.editorconfig` for supported layout and code-style rules.
  Enable code-style enforcement during builds and set adopted build-capable
  `IDE` diagnostics to warning or error. Run `dotnet format` verification for
  configured formatting and supported diagnostics. Not every editor style
  preference is build-enforceable; formatting does not prove design compliance.
* Map automated diagnostics to guideline rule IDs. Review unsupported rules,
  such as design and naming guidance without a configured analyzer, manually.
* Keep C# unit-test classes suffixed with `Specs` where compatible with the
  selected runner and repository conventions. The parity test naming convention
  is handled separately in the target standards.

Keep shared properties in the application's `Directory.Build.props` and verify
they take effect in every solution project, including tests. For example, the
following uses the .NET 10 recommended analysis baseline; confirm it and any
per-rule settings against the accepted standards before adoption:

```xml
<Project>
  <PropertyGroup>
    <Nullable>enable</Nullable>
    <EnableNETAnalyzers>true</EnableNETAnalyzers>
    <AnalysisLevel>10.0-recommended</AnalysisLevel>
    <EnforceCodeStyleInBuild>true</EnforceCodeStyleInBuild>
    <RunAnalyzersDuringBuild>true</RunAnalyzersDuringBuild>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
  </PropertyGroup>
</Project>
```

See the [SDK code-analysis properties](https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props#code-analysis-properties)
and [NuGet lockfile guidance](https://learn.microsoft.com/en-us/nuget/consume-packages/package-references-in-project-files#locking-dependencies).
Generate and review initial `packages.lock.json` files during approved setup,
then commit them and use locked-mode restore for validation.

Where required by the selected standards, configure layout options such as:

```ini
root = true

[*.cs]
indent_style = space
indent_size = 4
csharp_new_line_before_open_brace = all
dotnet_sort_system_directives_first = true
dotnet_separate_import_directive_groups = true
```

The 130-character guideline is not enforced by these settings; use an approved
analyzer if automated line-length enforcement is required, otherwise review it
manually. Likewise, map analyzer diagnostics to guideline IDs rather than
assuming every guideline has a built-in diagnostic.

Run the non-mutating checks in [test and verification setup](#test-and-verification-setup)
against the final code. Confirm command and analyzer behavior against the pinned
SDK and selected test runner before adding them to CI. Do not invent coverage
thresholds or claim these checks cover rules they do not enforce. Keep domain
types free of EF/HTTP dependencies. Template sample endpoints are not implemented
features. Do not add migrations until schema and data decisions permit them.

## Angular recipe

Use the initialized layout variables, the already selected `$AngularCliVersion`
and the confirmed Angular-compatible `$AngularProjectName`. The logical project
name is independent of the mapped frontend directory. Pass the mapped relative
directory while running generation from `$ModernRoot`:

```powershell
Set-Location -LiteralPath $ModernRoot -ErrorAction Stop
npm exec --yes --package="@angular/cli@$AngularCliVersion" -- ng new $AngularProjectName --directory $OutputLayout.frontend --routing --style scss --strict --standalone --skip-git --skip-install
if ($LASTEXITCODE -ne 0) { throw 'Angular workspace creation failed.' }
```

Before installing, inspect generated dependencies and pin the approved framework,
TypeScript, RxJS and tooling versions using the repository's package policy.
Then run from the generated frontend folder, using confirmed package versions:

```powershell
Set-Location -LiteralPath $FrontendRoot -ErrorAction Stop
npm install
if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
npm exec -- ng add "@angular/material@$MaterialVersion" --skip-confirmation
if ($LASTEXITCODE -ne 0) { throw 'Angular Material setup failed.' }
npm install --save-exact "@azure/msal-angular@$MsalAngularVersion" "@azure/msal-browser@$MsalBrowserVersion"
if ($LASTEXITCODE -ne 0) { throw 'MSAL package setup failed.' }
```

Retain the lockfile and use `npm ci` for subsequent reproducible installs. Check
the generated Material dependencies against the pinning policy as well.
Record and enforce the agreed Node.js and npm versions locally and in CI.
Use Angular routing, typed HttpClient services, reactive forms, strict templates
and Material theming. Configure MSAL only after tenant, scopes, account lifecycle
and token-handling decisions exist. Never put a client secret in the SPA.

Reuse the real `lint` script and existing compatible lint configuration. If absent,
configure approved, pinned Angular-compatible lint tooling before claiming the
scaffold is complete; `ng new` alone is not proof that linting exists. Cover
TypeScript, tests and Angular templates, not only JavaScript files. For an ESLint
setup, the non-mutating script can be `eslint . --max-warnings=0`, with matching
TypeScript/template configuration and scoped generated-output exclusions. If
using an Angular lint builder, configure its equivalent warning limit. Do not
replace existing lint scope with this example or use a success-only placeholder.

## Test and verification setup

Reuse approved runners. Add Playwright with a pinned version only when required
for UI parity; configure its target URL, isolated fixtures and authentication
without embedding credentials. Keep environment setup separate from test claims.

Use the initialized layout variables for restore and every quality gate, including
in CI. Restore dependencies when needed or in a clean CI environment. Initial
setup/dependency updates generate and review lockfiles; validation must not
regenerate them to bypass a mismatch:

```powershell
Set-Location -LiteralPath $ModernRoot -ErrorAction Stop
dotnet restore $SolutionPath --locked-mode
if ($LASTEXITCODE -ne 0) { throw 'Locked .NET restore failed.' }
npm --prefix $FrontendRoot ci
if ($LASTEXITCODE -ne 0) { throw 'Locked frontend restore failed.' }
```

Run the checks from the confirmed modern root, checking each exit code and
stopping on failure. After code-only fixes, rerun affected checks without
reinstalling dependencies:

```powershell
Set-Location -LiteralPath $ModernRoot -ErrorAction Stop
dotnet format whitespace $SolutionPath --verify-no-changes --no-restore
if ($LASTEXITCODE -ne 0) { throw 'C# whitespace verification failed.' }
dotnet format style $SolutionPath --verify-no-changes --no-restore
if ($LASTEXITCODE -ne 0) { throw 'C# style verification failed.' }
dotnet format analyzers $SolutionPath --verify-no-changes --no-restore
if ($LASTEXITCODE -ne 0) { throw 'C# analyzer verification failed.' }
dotnet build $SolutionPath --configuration Release --no-restore
if ($LASTEXITCODE -ne 0) { throw '.NET build failed.' }
dotnet test $SolutionPath --configuration Release --no-build --no-restore
if ($LASTEXITCODE -ne 0) { throw '.NET tests failed.' }
npm --prefix $FrontendRoot run lint
if ($LASTEXITCODE -ne 0) { throw 'Angular lint failed.' }
npm --prefix $FrontendRoot run build
if ($LASTEXITCODE -ne 0) { throw 'Angular build failed.' }
```

Also run repository-defined frontend type checks, unit tests and selected
Playwright flows in non-watch mode. Verify the whole agreed solution and frontend
lint scope, not only changed files. Fix in-scope failures and repeat after any
automatic fix; record commands, directories, tool versions, exit codes and logs
for the final code. Missing mandatory checks block completion. Actual named tests
and runner evidence, not successful scaffolding, permit parity verification.

Wire the same checks into the accepted CI system with failing exit codes
propagated and required build validation on the target branch. In a disposable
copy, confirm deliberate lint and enabled-analyzer violations fail the gates,
then remove them and confirm clean runs. Do not disable checks or broaden
exceptions to get green. Pipeline configuration and branch protection require
their own verification; this recipe does not establish either.

Use approved SQL MI test resources for managed-service-specific validation.
Do not provision resources, execute migrations or copy production data as part
of scaffolding. A missing environment is a reported block.
