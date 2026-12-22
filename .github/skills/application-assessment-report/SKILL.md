---
name: application-assessment-report
description: "Use when producing the plain-English, agency-facing application assessment report, plan on a page, best-practice scorecard and AI-credit ledger from final assessment packages, or publishing them as a private Pages portfolio - Brought to you by LegacyAppMod/Shared"
---

# Application assessment report

Turn final assessment packages into the executive-ready deliverable: a ten-section
**application assessment report**, a **plan on a page**, a **best-practice
alignment scorecard** and an **AI-credit ledger**, rendered as Markdown and an
offline, script-free HTML page with static SVG visuals, and optionally published
as a private GitHub Pages portfolio. It answers six questions: what the application
does, where it is now, the risks of leaving it, where it needs to go, the gap, and
what the agency must provide or decide next.

The report summarises earlier work. It adds **no new scanning**, implementation
plan, deck, deployment or approval.

## Prerequisites

| Need | Provided by |
|---|---|
| Final reconciled evidence package (`evidence.json`) — required | `assessment-reconciliation` skill (Assessment Reconciler agent) |
| Confirmed brief and final options assessment (`assessment.json`) — used when present | `modernisation-options-assessment` skill (Modernization-Architect-v2 agent) |
| End-to-end review `findings.json` — used when present | a prior review run |
| Schemas, validator and AI-usage ledger template | `assessment-artifact-contracts` skill |
| Complexity rubric (effort bands) | `modernisation-options-assessment/references/complexity-rubric.md` |
| Interactive architecture diagrams (optional) | the `archify` skill, if installed |

Python 3.10+ with the standard library is enough to render and publish. The
contracts validator has its own `requirements.txt`.

## Set up in a repository

1. Copy these skill folders into `.github/skills/`:
   `application-assessment-report`, `assessment-artifact-contracts`,
   `modernisation-options-assessment` (and `assessment-reconciliation` to produce
   the evidence package).
2. Add `.github/assessment-report-config.json`
   ([example](./assets/assessment-report-config.example.json)):
   * `theme`: `neutral` (default), `public-sector`, a JSON file path, or an object that
     `extends` a preset (see [themes](./references/application-assessment-report.md#plain-language-layout-and-visuals));
   * `policyPack`: the [policy pack](./references/policy-packs/) whose mandatory
     policies join the core frameworks in the scorecard (for example
     `public-sector`). Omit it to use the core frameworks only. To add a pack, copy
     [`_template.md`](./references/policy-packs/_template.md) and fill it from
     published sources.
3. Optional: copy [`assets/assessment-pages.workflow.yml`](./assets/assessment-pages.workflow.yml)
   to `.github/workflows/assessment-pages.yml`, set the branch and make the Pages
   site private.

## Procedure

Follow the [report reference](./references/application-assessment-report.md) for
sections, IDs, visuals and provenance rules, and the
[scorecard rubric](./references/scorecard-rubric.md) for ratings.

1. Use only final packages and read them without modification. Create
   `compiled-assessment/<app-slug>/<YYYYMMDD-HHMMSS>-report-<hex>/` and list any
   superseded report or executive runs in `supersedes`. Never edit prior runs.
2. Infer exposure, personal data, classification, criticality and skills
   availability from code and configuration, with evidence. Mark them
   `inferred-agency-to-confirm` and add each as an `AGY-###` input in the plan.
3. Take support end dates only from official lifecycle sources, cited; otherwise
   null with a reason.
4. Score best-practice alignment against the core frameworks plus the configured
   policy pack. Ratings are categories; never numbers, averages or compliance claims.
5. Give effort as T-shirt bands from the confirmed complexity points (or `withheld`),
   plus skill profiles and roles. No hours, durations, dates, FTE or currency.
6. Record AI consumption in `ai-usage.json` for every contributing session. Query
   the session store where available (AI credits = `total_nano_aiu / 1e9`); mark
   unavailable sessions `not-recorded` and running ones `in-progress`; add size
   normalisers. Never estimate or price usage.
7. Write for agency executives in plain English: short sentences, everyday words,
   each acronym explained once. Fill `glance` (six answers) and `inShort` (one
   sentence per section). Keep every fact, figure, ID, path, date, URL and name.
8. Optionally add current- and target-state Archify `architecture` diagrams (verified
   facts only) to the run directory and list them in `diagrams` with SHA-256 hashes.
9. Render, check and validate (paths relative to this skill):

   ```bash
   python scripts/render_report.py <run>/assessment-report.json --workspace .
   # only when this run rewrites an earlier report:
   python scripts/compare_report_facts.py <old-run> <run> --allow <run>/fact-preservation-allow.json --out <run>/fact-preservation.json
   ```

   Then run the `assessment-artifact-contracts` validator on `ai-usage.json`,
   `plan-on-a-page.json --workspace`, `assessment-report.json --plan … --workspace`
   and `scorecard.json --workspace`, and record receipts. Disclose checks not run.
10. Optionally publish: `python scripts/build_portfolio_site.py --workspace . --out _site`.

## Exclusions

Implementation tasks, backlogs, schedules, RACI, deployment, priced estimates,
ROI/TCO and decks are out of scope. "Agency" means the organisation that owns the
application; it is part of the artifact contract (`AGY-###`,
`inferred-agency-to-confirm`).

> Brought to you by LegacyAppMod/Shared
