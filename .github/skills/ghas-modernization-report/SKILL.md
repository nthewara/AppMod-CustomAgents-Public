---
name: ghas-modernization-report
description: Pull GitHub Advanced Security data (CodeQL code scanning, Dependabot and secret scanning alerts) from GitHub or GHE.com with the gh CLI, strictly read-only. Turn it into a customer-facing security posture report for a legacy application modernization assessment, with a self-contained HTML report, a findings CSV, per-application markdown sections to paste into each app assessment, and an optional cross-reference with `modernize assess` (GitHub Copilot modernization CLI) results. Use this whenever the user mentions GHAS, code scanning or CodeQL alerts, Dependabot or vulnerable dependencies, secret scanning, the GitHub security overview, or wants a security report, security debt summary, vulnerability section or remediation plan for a customer, agency or application assessment, even if they don't say "GHAS" (e.g. "pull the security alerts for this customer's repo and write them up for the customer").
---

# GHAS security report for modernization assessments

This skill turns GitHub Advanced Security alerts into something a customer can act on during modernization. It doesn't just count alerts. It answers three questions:

1. **Where is the risk?** By application, by severity and by type.
2. **What clears it most efficiently?** Fix now, absorb into the modernization, or fix in code whatever the target.
3. **How far can the customer trust the picture?** Coverage gaps, duplicates and heuristics, stated plainly.

The scripts do all the counting, so the numbers are reproducible. You decide the application grouping, write the narrative, and check the result.

## Ground rules

These protect the customer's data and the user's relationship with them. They are not optional.

- **Read-only, always.** Use only `scripts/fetch_ghas.py`, which issues nothing but `gh api --method GET`. Never dismiss or reopen alerts, create issues, PRs, branches or commits, change settings, enable features, or trigger scans or autofixes. That applies to the GHE org and to the user's own repos (don't commit or push reports anywhere unless explicitly asked). If a fix needs a write, describe it and let the user do it.
- **One customer per report.** An org may hold a separate repository for each customer. Fetch with `--repo` for that customer only, so no other customer's data enters the working folder or the report. An org-wide run (no `--repo`) is a portfolio view for the user's internal use. Label it that way and never hand it to a customer.
- **Secrets stay secret.** Values are never fetched (`hide_secret=true`) and never shown. Don't open blob or location URLs to "check" a secret. Report type, file and line only.
- **Write outside git working trees.** Default output: `~/ghas-reports/<customer-slug>/<YYYY-MM-DD>/`. The customer clones under `~/sources/<ORG>/<REPO>/` are working trees of the GHE repos. Read assessment files there, but don't write into them unless the user asks.

## Workflow

`S=~/.claude/skills/ghas-modernization-report/scripts` and `OUT=~/ghas-reports/<customer-slug>/<date>` below.

### 1. Scope

Settle the host, org, repo(s) and customer display name. Infer them from the request where you can and confirm only what's ambiguous. The commands below use `<HOST>` (`github.com`, `<tenant>.ghe.com` or a GHES hostname), `<ORG>`, `<REPO>` and `<Customer>` as placeholders. Replace them before running anything. If you don't know a repo's customer display name, ask rather than guess.

### 2. Pre-flight

```bash
gh auth status --hostname "<HOST>"
```

The default `repo` + `read:org` scopes have been enough. If alerts return 403 or 404, see `references/github-api.md`. The usual fix is `gh auth refresh -h <host> -s security_events`, which the **user** runs.

### 3. Fetch (read-only)

```bash
mkdir -p "$OUT"
python3 "$S/fetch_ghas.py" --host "<HOST>" --org "<ORG>" --repo "<REPO>" --out "$OUT/snapshot.json"
```

Add `--state all` if the user wants remediation progress (fixed or dismissed counts). The snapshot also records per-repo coverage: languages, how much code CodeQL can analyse, the last CodeQL run per language, and whether Dependabot and secret scanning are on.

### 4. Pass 1: numbers and grouping

```bash
python3 "$S/build_report.py" "$OUT/snapshot.json" --customer "<Customer>" --summary-only --out-dir "$OUT"
```

Read the per-application lines it prints and `folder_preview` in `$OUT/summary.json`, then choose how alerts group into **applications**:

| Repo layout | Option |
|---|---|
| One application per repo | default (`--group-by repo`) |
| One application per top-level folder (`<App1>/`, `<App2>/`) | `--group-by folder` |
| Applications nested deeper (`<folder>/<subfolder>/<group>/<App>`) | `--group-by folder --folder-depth 4` |
| Irregular | `--app-map app-map.json` with `{"<REPO>/<folder>/.../<App>": "<App>"}` (longest prefix wins) |

Match the customer's own application names. The folder names under `~/sources/<ORG>/<REPO>/Assessments/` are the best guide. Re-run pass 1 until the application list looks right.

### 5. Pick up the modernization assessment (if there is one)

```bash
find ~/sources/"<ORG>"/"<REPO>"/Assessments -name aggregate-report.json -not -path '*/node_modules/*'
```

Pass each with `--modernize-report <path>` (repeatable). Assessed applications are matched to GHAS applications by their local path inside the repo clone, falling back to the name. Several modules of one app in a report are merged. A "no open GHAS findings matched" row means the app is clean, outside the scan, or named differently. Check which before you tell the customer it's clean.

The custom-agent assessments (`<App>-Assessment.md`) usually list dependency vulnerabilities and code security as *unassessed* or *partial*. This report is the evidence that fills that gap.

### 6. Write the narrative

Read `$OUT/summary.json` and `references/report-writing.md`, then write `$OUT/narrative.md` (executive summary, key risks, recommendations, next steps). Use only numbers from summary.json. If you skip this step the report falls back to an auto-generated summary, which is fine for a draft but generic.

### 7. Build the report

```bash
python3 "$S/build_report.py" "$OUT/snapshot.json" --customer "<Customer>" --group-by folder \
  --narrative "$OUT/narrative.md" \
  --modernize-report "<path>/aggregate-report.json" \
  --prepared-by "<Name>, <Organisation>" \
  --out-dir "$OUT"
```

Optional flags: `--title`, `--no-links` (drops links to GHE alerts, for recipients without GHE access), `--repos A,B` (filter an existing multi-repo snapshot).

### 8. Check it

Open `report.html` in a browser, or take a headless screenshot, and look at it. Check for overflowing tables, empty sections and odd application names. To make a PDF:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --no-pdf-header-footer \
  --print-to-pdf="$OUT/report.pdf" "file://$OUT/report.html"
```

### 9. Hand over

Tell the user:
- the output paths,
- 3–5 headline numbers (unique findings, critical and high, secrets, the top application, the framework-upgrade share),
- the caveats that matter for this customer (coverage gaps, build mode none, heuristics).

Point them to `sections/<App>.md` for pasting into each `<App>-Assessment.md`. Don't edit those files unless asked.

## Outputs

| File | Use |
|---|---|
| `report.html` | Customer-facing report. Self-contained (no external assets), light and dark, prints to A4 |
| `sections/<App>.md` | Per-application "Security posture" section in assessment style: severity table, remediation paths, top rules and packages, secrets, *checks performed* and *not covered* |
| `findings.csv` | Every open finding with app, workstream, origin, OWASP, fix version. No secret values |
| `summary.json` | All computed numbers. Source for the narrative |
| `snapshot.json` | Normalised raw data. Rebuild reports offline without calling GitHub again |

## How findings are classified

Rules live in `assets/modernization_map.json`. Edit them there, not in code.

- **Remediation path (workstream).** Each finding gets exactly one:
  - *Rotate exposed secrets*: immediately.
  - *Code remediation*: own-code defects that survive a rehost or replatform.
  - *Configuration and build hardening*: Web.config cookie and header flags, debug builds, HTTP Maven repositories.
  - *Framework and runtime modernization*: EOL frameworks (AngularJS, jQuery < 3, Bootstrap < 5, Spring < 6, Log4j 1, Axis 1, …), major-version upgrades, and CodeQL hits inside bundled third-party libraries.
  - *Patch-level dependency upgrades*: same-major fixes.
  - *Remove backup and duplicate code*: anything under Backup, Old or Copy folders.
  - *No patched version available*.
  - *Code quality*.
- **Code origin.** Path heuristics sort code into application code, bundled third-party library, backup or duplicate copy, and test or non-production.
- **Unique findings.** Alerts collapse when the rule, file name, line and message match (copied folders), or when the advisory and package match across manifests. Lead with unique counts. Raw alert counts overstate legacy code bases.
- **Priority per application.** *Immediate* if any critical finding or exposed secret, otherwise the highest severity present.
- **OWASP Top 10 (2021).** Mapped from CWE tags. Dependabot findings count as A06 and secrets as A07. Indicative only.

When the customer asks why something landed where it did, explain the rule above. If a mapping is wrong for their estate, change `modernization_map.json` and rebuild. That needs no re-fetch.

## Messages that usually matter

- Security debt is part of the modernization business case. Show which findings the modernization absorbs (framework-upgrade share) and which it won't (code remediation).
- Quick wins cut the count before migration starts: deleting backup copies, config fixes and patch upgrades (`totals.now_count`).
- Exploit likelihood beats labels. A "medium" jQuery CVE with EPSS above 80% deserves the top line.
- Coverage limits are findings too. VB6, ColdFusion, T-SQL, PL/SQL and VB.NET aren't analysed by CodeQL, and build mode none misses some data flow. Say it explicitly for repos where the analysable share of code is low.

## Files

- `scripts/fetch_ghas.py`: read-only fetch and normalisation. Strips secret values and token-bearing URLs.
- `scripts/build_report.py`: enrichment, aggregation, HTML, CSV and sections. Stdlib only, never calls GitHub.
- `assets/modernization_map.json`: workstreams, origin regexes, code rules, EOL package list, OWASP map, chart colours.
- `references/report-writing.md`: narrative tone, structure, and where each fact comes from.
- `references/github-api.md`: endpoints, permissions, error meanings, and the list of calls never to make.
