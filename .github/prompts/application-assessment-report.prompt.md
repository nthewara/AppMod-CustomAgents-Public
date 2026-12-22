---
description: "Produce the agency-facing ten-section application assessment report, plan on a page, scorecard and AI-credit ledger from final assessment packages."
argument-hint: "evidence.json path; optional confirmed brief, assessment.json, review findings.json, contributing session IDs"
---

# Application assessment report

Load the `application-assessment-report` skill and follow its procedure, together
with the `assessment-artifact-contracts` skill. Resolve fallback reads from the
workspace root under `.github/skills/`.

* Use only final packages, read without modification, and write a new
  `compiled-assessment/<app-slug>/<YYYYMMDD-HHMMSS>-report-<hex>/` run directory.
* Use the theme and policy pack from `.github/assessment-report-config.json`.
* Answer, in this order: what the application does; where it is now; what the
  risks of leaving it are; where it needs to go; what the gap is; what the agency
  must provide or decide next.
* Record AI consumption for every contributing session given as an argument.
* Render, run the fact-preservation check when rewriting an earlier report, and
  validate `ai-usage.json`, `plan-on-a-page.json`, `assessment-report.json` and
  `scorecard.json` with the contracts validator. Optionally build the site.

No new scanning, implementation plan, deck, deployment or approval is produced.
