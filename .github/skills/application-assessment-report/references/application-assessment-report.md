---
description: "Produce the agency-facing ten-section application assessment report and a plan on a page from final assessment packages."
---

# Application assessment report and plan on a page

The agency-facing deliverable answers six questions: **what the application does,
where it is now, what risks exist, where it needs to go, what the gap is, and what
the agency needs to do next.** It summarises and links the technical options
report. It does not replace that report, and it adds no new scanning.

## Inputs

Required inputs:
- a final reconciled evidence package.

Used when present:
- the confirmed brief;
- the final options assessment;
- the end-to-end review `findings.json`;
- an `ai-usage.json` ledger.

The report, plan and scorecard are validated together. A missing input makes the
dependent content `withheld` or `not-assessed`; it never becomes an assumption.

## Report sections (fixed order and HTML section IDs)

| # | Section | `id` | Content and rules |
|---|---|---|---|
| 1 | Application executive summary | `executive-summary` | What the application does, the business functions and information it supports, and its users. Plain English, with FEAT IDs. Open with a 2–3 sentence headline that answers the six questions. |
| 2 | Current-state assessment | `current-state` | Technology, hosting, data, integrations and notable characteristics, each with evidence. Link the technical report for depth. |
| 3 | Target-state gap | `target-gap` | `GAP-###` rows by area: current, target under the preferred option, the gap, size (`small`/`medium`/`large`/`unknown`), and linked change areas. Where the target is unconfirmed, say so. |
| 4 | Modernisation pathway | `pathway` | The preferred option and its fallbacks, with component dispositions using the seven programme categories (e.g. Refactor, Rebuild). Keep conditions visible. |
| 5 | Risk of leaving it as-is | `inaction-risk` | `RISK-###` rows by category: `unsupported-technology`, `patching`, `vulnerability`, `skills`, `operational`, `compliance`. Each has a consequence and, where applicable, a support end date backed by an official lifecycle reference. |
| 6 | Security and data considerations | `security-data` | Exposure (internal/public/mixed), personal data, data classification, business criticality, and `SEC-###` cyber considerations. |
| 7 | Best-practice alignment | `scorecard` | The ten `practiceAlignment` areas (today and under the preferred option), then assessment confidence (the ten categorical dimensions and `processStage`) as a compact note, from the [scorecard rubric](./scorecard-rubric.md). Runs without `practiceAlignment` show the confidence scorecard instead. |
| 8 | Resource and effort indication | `effort` | A T-shirt band per option from the band table in the [complexity rubric](../../modernisation-options-assessment/references/complexity-rubric.md), plus the skill profiles and roles needed. No hours, durations, dates, FTE or currency. |
| 9 | Assessment consumption and cost | `consumption` | AI credits from the ledger; measured vs unrecorded sessions; size normalisers (components, projects, source files, lines of code) and credits per unit. Credits are never converted to currency. |
| 10 | Next step into planning | `next-step` | A summary of the plan on a page and the agency inputs that block execution. |

## Plain language, layout and visuals

Write for agency executives: short sentences, everyday words, no consultant-speak,
and each acronym explained once (for example "SSIS (data-transfer jobs)"). Simplify
the wording, never the facts: every figure, ID, path, date, URL and name stays.

The HTML report is one page that is easy to scan:

1. **At a glance**: six cards that answer the six questions, from the optional
   `glance` object (`whatItDoes`, `whereItIsNow`, `biggestRisks[]`,
   `whereItNeedsToGo`, `theGap`, `nextStep`), plus the process-stage tracker.
2. A sticky section menu and "Back to top" links.
3. Each of the ten sections opens with a one-sentence **In short** (optional
   `inShort.<section-id>`) and a visual, then puts the full tables and evidence in a
   `<details>` block. No JavaScript is used.

The validator caps each glance item and In-short sentence at 30 words and the
average sentence length at 20 words.

`scripts/render_report.py` draws every visual as a static inline SVG (or plain
HTML/CSS) from the JSON. Each SVG has a `<title>` and `<desc>`, and every rating
is shown with colour **and** text.

The stylesheet (`render_report.STYLE_TEMPLATE`, shared by the portfolio site) has a
fixed layout: charcoal masthead bar, light-grey page hero with breadcrumb and heavy
headline, boxed cards with a 6px base, a single brand accent, square-cornered tags,
charcoal footer, and a `prefers-color-scheme` dark mode. It uses a system font stack
and loads no fonts or images.

Branding comes from a **theme** in [`assets/themes/`](../assets/themes/): brand,
charcoal and accent colours (light and dark), the font stack, the page language,
the masthead wordmark text and the portfolio footer note. Presets:

| Preset | Use |
|---|---|
| `neutral` (default) | No organisation branding; blue accent |
| `public-sector` | Government agencies in any jurisdiction, without official branding; teal accent and a "not an official government publication" footer note |

Select a theme with `--theme <preset|file.json>` or with `"theme"` in
`.github/assessment-report-config.json`. A theme object or file may `extends` a
preset and override only what differs, for example
`{"extends": "neutral", "masthead": {"title": "Contoso"}, "light": {"brand": "#5c2d91"}}`.
Theme values are validated: colours must be hex, text is escaped, and nothing can
add scripts, URLs or imports. The masthead is a text wordmark only; never add a
government crest or logo. The `assets/*.template.html` files carry the `neutral`
stylesheet; when you change `STYLE_TEMPLATE`, re-sync their `<style>` blocks (a
test checks they match).

| Section | Visual |
|---|---|
| At a glance | Process-stage tracker (six stages, current one highlighted) |
| 1 | Business-function cards with feature counts; user chips |
| 2 | Link to the interactive current-state diagram; area chips |
| 3 | Gap chart: today → target arrow per `GAP-###`, arrow length by size; link to the target-state diagram |
| 4 | Component × disposition grid (seven programme dispositions) |
| 5 | Support timeline: `supportEnd` dates against the report date (red ended, amber within a year, green supported) |
| 6 | Badges for exposure, personal data, classification and criticality, marked "Agency to confirm" where inferred; `SEC-###` chips |
| 7 | Framework cards; today and expected-under-option tallies; alignment chart (one row per area, dot = today, ring = preferred option, ordinal columns Not aligned, Partly aligned, Aligned, Not yet assessed); then an "How confident is this assessment?" note with compact confidence tiles. Older runs: confidence radar on ordinal rings |
| 8 | S/M/L/XL band strip per option (or withheld); skill chips by availability |
| 9 | AI-credit bars per session, with dashed ghost bars for sessions not recorded; size tiles |
| 10 | Phase chevrons, agency-input counts by type, link to the plan |

The plan on a page shows the `PH-n` chevron flow, agency inputs grouped by type as a
checklist, and the entry criteria as tick boxes.

### Interactive architecture diagrams

Current- and target-state diagrams may be authored as Archify `architecture` specs
(showcase quality, at most 12 primary nodes, verified facts only; the target
diagram must not name services that have not been selected). Deliver them into the
run directory and list them in the report's optional `diagrams` array
(`kind`, `title`, `specPath`, `specSha256`, `htmlPath`, `sha256`). They are separate
pages that need inline script; the report links to them and never embeds them.

## Evidence and provenance rules

* Every statement carries `provenance`:
  * `observed`: from source/config;
  * `reported`: from a scanner or other report;
  * `inferred-agency-to-confirm`;
  * `agency-confirmed`.
* Code can't prove exposure, data classification, criticality or skills
  availability. Infer them with evidence, mark them `inferred-agency-to-confirm`,
  and link each one to an `AGY-###` confirmation in the plan on a page. The
  validator enforces this link.
* Support end dates come only from official lifecycle sources (vendor lifecycle
  pages, published support policies), cited in `references`. If a date can't be
  confirmed it stays null, with a reason.
* Copy figures and IDs verbatim from the inputs. Don't add costs, ROI, schedules or
  numeric thresholds.

## Plan on a page

A standard planning handoff, not a delivery plan. Sections and HTML IDs:

| Section | `id` | Rules |
|---|---|---|
| Objective | `objective` | One sentence: the outcome sought. |
| Pathway | `pathway` | The preferred option and whether it is conditional. |
| Scope by phase | `phases` | `PH-n`: name, scope and exit criteria. No dates, durations or sprint/task breakdown. |
| Agency inputs and decisions | `agency-inputs` | `AGY-###`, typed `decision`/`information`/`confirmation`/`access`, with why it's needed and linked report IDs. Owner may be null ("to be assigned"). |
| Entry criteria into execution | `entry-criteria` | Conditions that must hold before delivery starts. |
| Effort | `effort` | The band for the preferred option (or `withheld`), with skill profiles. |
| Key risks | `risks` | Report `RISK-###` IDs with the planned response. |

## Generation

1. Create `compiled-assessment/<app-slug>/<YYYYMMDD-HHMMSS>-report-<hex>/`. Never
   edit prior runs. List superseded runs in `supersedes`.
2. Write the following:
   * `assessment-report.json` (`application-assessment-report`);
   * `plan-on-a-page.json`;
   * `scorecard.json` with `processStage`, `presentation: application-report` and
     `practiceAlignment` (see the [scorecard rubric](./scorecard-rubric.md));
   * a refreshed `ai-usage.json`.
3. Render the Markdown and HTML from the same data with
   `python scripts/render_report.py <run>/assessment-report.json --workspace .`.
   It follows the layout in the
   [report MD](../assets/application-assessment-report.template.md),
   [report HTML](../assets/application-assessment-report.template.html),
   [plan MD](../assets/plan-on-a-page.template.md) and
   [plan HTML](../assets/plan-on-a-page.template.html) templates, and:
   * escapes untrusted text;
   * keeps the restrictive CSP;
   * uses no scripts or external resources (static SVG only);
   * leaves no unresolved placeholders.
   When the run rewrites an earlier report (for example a plain-language pass),
   run `python scripts/compare_report_facts.py <old-run> <new-run> --allow
   <new-run>/fact-preservation-allow.json --out <new-run>/fact-preservation.json`.
   Every number, ID, date, URL, path and name that disappears must be listed in the
   allow-list with a reason.
4. Validate with the contracts validator:
   * `ai-usage.json`;
   * `plan-on-a-page.json --workspace`;
   * `assessment-report.json --plan … --workspace`;
   * `scorecard.json --workspace`.

   Disclose checks not performed.

## Publishing

`scripts/build_portfolio_site.py` builds a static site from the latest report run of
each application. It produces:
* an index with one card per application: stage (with a mini stage tracker),
  readiness, best-practice alignment today (mini strip and tally; older runs show a
  mini radar and confidence tally), pathway, effort band and AI
  credits, plus the same facts in a comparison table;
* per application, a landing page with document cards, then the report, plan on a
  page, technical options report and review;
* the interactive diagrams listed in each report's `diagrams`, after checking their
  SHA-256 and that they load nothing from the network.

Published pages use the current theme even when the run was rendered earlier:
the site build swaps in `render_report.STYLE`, adds the masthead bar and turns the
eyebrow into a breadcrumb. Run directories, their HTML and validation receipts are
never edited; only the published copy is restyled.

Every table (rendered or published) goes through `render_report.enhance_tables`:
each column heading can be dragged to resize the column (CSS `resize`, no script),
short cells such as IDs and ratings stay on one line, long prose cells get a
readable minimum width, and words are never split mid-word (the table scrolls
sideways instead).

It publishes HTML only, with no JSON or source. Every page keeps the strict
no-script CSP, except the diagram pages, which get a narrow CSP: `default-src
'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:;
img-src data: blob:; connect-src 'none'; base-uri 'none'; form-action 'none'`.
The repository workflow deploys it to access-controlled (private) GitHub Pages; copy
[`assets/assessment-pages.workflow.yml`](../assets/assessment-pages.workflow.yml) to
`.github/workflows/` to set this up in a new repository.
