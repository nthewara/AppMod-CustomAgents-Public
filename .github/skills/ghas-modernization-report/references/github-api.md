# GitHub API notes (read-only)

Everything goes through `gh api --method GET --hostname <host>`. On GHE.com (data residency, for example `<tenant>.ghe.com`), `gh` routes `--hostname <tenant>.ghe.com` to `api.<tenant>.ghe.com` automatically. On GHES, pass the server hostname.

## Endpoints used by fetch_ghas.py

| Data | Org scope | Repo scope |
|---|---|---|
| Code scanning alerts | `GET /orgs/{org}/code-scanning/alerts` | `GET /repos/{o}/{r}/code-scanning/alerts` |
| Dependabot alerts | `GET /orgs/{org}/dependabot/alerts` | `GET /repos/{o}/{r}/dependabot/alerts` |
| Secret scanning alerts | `GET /orgs/{org}/secret-scanning/alerts?hide_secret=true` | `GET /repos/{o}/{r}/secret-scanning/alerts?hide_secret=true` |
| Repo metadata | `GET /orgs/{org}/repos` | `GET /repos/{o}/{r}` |
| Languages (coverage) | – | `GET /repos/{o}/{r}/languages` |
| CodeQL analyses (coverage) | – | `GET /repos/{o}/{r}/code-scanning/analyses` |

Enterprise scope (`--enterprise slug`) uses `/enterprises/{slug}/…` for the three alert types. It needs an enterprise owner or security manager, plus `read:enterprise` on the token.

Paging uses `--paginate --slurp` with `per_page=100`. `state=open` is the default. `--state all` omits the filter, so fixed and dismissed alerts come back too. Secret scanning only has `open` and `resolved`.

## Permissions

- **Org members with access to the repos.** The `repo` + `read:org` scopes that `gh auth login` grants by default are enough to read alerts on private repos where the user has read access and security alerts are visible to them.
- **Org-level endpoints** need an org owner or security manager. If they return 403 or 404 but the repo endpoints work, fetch per repo with `--repo`.
- **Missing scope.** The fix is `gh auth refresh -h <host> -s security_events`. That changes the user's own token, so suggest the command and let the user run it. Don't run it yourself.

## Common responses

| Response | Meaning | What to do |
|---|---|---|
| 404 `no analysis found` (code-scanning/analyses) | Code scanning has never run on that repo | Report it as not enabled. Don't enable it. |
| 403 `Advanced Security must be enabled` | GHAS is off for the repo | Report it as a coverage gap |
| 403 `Dependabot alerts are disabled` | Dependabot is off | Report it as a coverage gap |
| 404 on secret scanning | Secret scanning is off or you lack access | Report it as unknown or off |
| 403 `Resource not accessible by integration` / `must have admin rights` | Insufficient role | Ask the user for a security-manager-capable account, or scope to the repos they can see |
| 429 / secondary rate limit | Too many calls | Wait and retry. Use `--skip-coverage` for big orgs |

## Fields worth knowing

- Code scanning: `rule.security_severity_level` (critical/high/medium/low, CVSS-derived) is the severity used. `rule.severity` (error/warning/note) is the query's own level. `most_recent_instance.environment` holds `build-mode` (`none` means no compilation). `rule.tags` carries `external/cwe/cwe-NNN`.
- Dependabot: `security_advisory.severity`, `security_vulnerability.first_patched_version.identifier`, `dependency.scope` (runtime/development), `dependency.relationship` (direct/transitive/unknown; NuGet `packages.config` gives unknown), `security_advisory.epss.percentage`.
- Secret scanning: `secret_type_display_name`, `validity` (active/inactive/unknown), `first_location_detected.path`, `push_protection_bypassed`. The `secret` field holds the literal value. `hide_secret=true` removes it, and fetch_ghas.py also drops it defensively.

## Never call

Any `POST`, `PATCH`, `PUT` or `DELETE`, for example `PATCH /repos/{o}/{r}/code-scanning/alerts/{n}` (dismiss), `PATCH …/dependabot/alerts/{n}`, `PATCH …/secret-scanning/alerts/{n}`, `PUT …/vulnerability-alerts`, `PATCH …/code-scanning/default-setup`, autofix creation, issue or PR creation. If the user wants any of these, explain what it would change and let them do it.
