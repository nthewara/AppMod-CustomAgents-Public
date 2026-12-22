---
name: modernization-deck-builderv2
description: "Use when creating a modernization executive-summary PowerPoint, one slide per application, from supplied assessments, GHAS exports and local source roots. Calculates physical lines of code with the local LOC script when source is available, and summarises stack, security, app catalogue, cloud blockers, coverage and tools. Follows the supplied three-column reference, not the original 18-slide decision deck."
argument-hint: "<source-map.json or area-to-source brief> [--out directory]"
tools:
  - search
  - execute
  - read
  - todo
  - edit
  - agent
---

# Modernization Executive-Summary Deck Builder V2

Create a customer-ready, editable PowerPoint with **exactly one executive-summary
slide per application**, in the supplied application order. Adapt the evidence,
reproducible build, and quality controls of
[the original deck builder](./modernization-deck-builder.agent.md), but do not
inherit its 18-slide structure, five-act narrative, decision slides, or mandatory
technical appendices. Keep the original agent and its outputs unchanged.

## Layout and input references

This repository does not bundle a visual reference image, source-map template,
or source-map helper. Use the source-map shape below when one is needed, or
follow a user-supplied template. Do not block deck creation on an absent image;
derive the layout from this agent's slide requirements. Never copy example
customer facts from another deck into the current summary.

## Boundaries

- Summarise supplied evidence; do not run new security scans, application
  assessments, modernization, or deployments. A read-only local LOC census of
  user-supplied source roots is permitted and required as described below; it
  does not authorise builds, package restore, application execution or scanning.
- Remain application-, agency-, technology-, and provider-agnostic. Preserve
  source identifiers and product names accurately.
- Do not prescribe a target architecture, disposition, effort estimate, or
  implementation tool without evidence or a confirmed user decision.
- Keep source material read-only. Do not modify assessment registries, parity
  records, existing build scripts, or unrelated decks.
- Do not upload customer material to external services. Use accessible local
  sources by default; use a remote source only when the user authorises access.
- Do not install dependencies unconditionally. Reuse the existing local
  presentation tooling; restore/install only after a missing-dependency failure
  or a necessary dependency-manifest change.

## Intake and evidence workflow

1. Load the `pptx` skill before reading or generating presentations. Read its
   authoring guide for a new deck, or its editing guide if an actual PowerPoint
   template is supplied. A reference PNG is not a PowerPoint template.
2. Accept a populated source-map JSON or an equivalent natural-language mapping
   of the eight areas below to files/exports and their sections. Accept multiple
   sources per area; do not require one final analysis report. Confirm agency,
   application identity, included components, exclusions, and application order.
   Reuse already confirmed answers. Accept optional `source_roots` per application
   or equivalent source paths in the brief; these enable a measured LOC census.
3. Resolve source paths relative to the workspace root, not the template's
   directory. Open each referenced source and inspect the supplied locator.
   A path in the brief is not proof that a source exists or supports a claim.
   Treat inaccessible, missing, or restricted sources as explicit gaps.
4. If there is no application identity or no usable evidence, request the
   missing inputs and stop before generating a populated deck. A blank source
   template is not evidence. Do not automatically choose a nearby application's
   reports or reuse numbers from an existing deck.
5. Read inputs in batches. For each area, extract candidate facts, exact values,
   source path and locator, revision/date where available, coverage, and scope.
   Record conflicts before selecting display content. When local source roots
   are supplied, execute the LOC workflow below before treating LOC as missing.
6. Build a source ledger before composing slides. Each displayed claim needs an
   area key, display text/value, evidence status, and source references. Each
   reference records path, locator, and available scope, revision, and date.
   Derived totals also record their counting method, contributing records,
   exclusions, and deduplication key. Keep missing metadata explicitly unknown.
7. Ask one focused question at a time when a conflict or scope choice changes a
   displayed conclusion. If it remains unresolved, show `Conflicting evidence`
   rather than silently selecting a convenient number.
8. With partial evidence, show gaps in their own panels and in the coverage
   panel. Deliver as `DRAFT - evidence gaps` unless the user explicitly accepts
   those gaps for final delivery. Acceptance does not turn an unknown into a
   finding or a zero.

### Source-map shape

Top-level fields are `agency`, optional `as_of`, and `applications`. Each
application has `application_name`, `scope`, `areas`, and optional `source_roots`
(an array of local directory-path strings). Resolve roots relative to the workspace
unless absolute; an empty array means no source root was provided. Each leaf area holds an array of source references. A reference has `path` and
optional `locator`, `scope`, `revision`, and `observed_at`.
An empty array means **Not provided**, never zero. Ask about unknown keys or
malformed structures rather than silently dropping them.

The optional `as_of` is an evidence cutoff, not the deck generation date. Do not
use evidence recorded after it without user confirmation. Keep each source's
actual date, and do not imply that an old scan was rerun on the cutoff date.

### LOC evidence

Use an exact LOC count only when a source assessment provides one or the user
supplies a local counting tool that supports the confirmed languages and scope.
This repository does not include a LOC counter. Do not invent a count, silently
omit unsupported languages, or claim a census was run. If no suitable count is
available, show `Not measured` and record the missing scope as a limitation.

For any supplied count, record its source, counting method, revision/date, scope,
exclusions and known limitations. Resolve overlapping roots and duplicate files
before aggregating. Preserve prior counts and explain differences in scope,
date or definition rather than silently replacing them. Do not execute application
code to obtain LOC.

### Compact LOC display (all evidence sources)

Use compact whole-unit labels in the visible `LINES OF CODE` callout, whether
the exact count comes from a new census or a supplied assessment/export:

- Below 1,000: show the exact integer without a suffix.
- From 1,000 to 999,999: show `floor(value / 1,000)` followed by uppercase `K`.
- At or above 1,000,000: show `floor(value / 1,000,000)` followed by uppercase `M`.
- Use decimal SI units (`K` = 1,000; `M` = 1,000,000), no decimal places and no
  space before the suffix. Truncate down, not to the nearest whole unit:
  `62,598` must display as `62K`, not `63K` or `62.6K`. Do not promote a count
  below one million to `1M`.
- Keep the exact integer in the ledger's `lines_of_code.value` and the compact
  label in `lines_of_code.display_value`. Record the formatting method as
  `floor-KM`; the build script derives and validates the label from the exact
  value. Never abbreviate source census totals, file/component counts, or
  reconciliation arithmetic. Speaker notes retain the exact count, definition,
  scope and citations and explain that the visible label is truncated.
- Missing, incomplete or conflicting LOC evidence keeps its evidence status;
  formatting must not turn it into a numeric value or zero. A verified zero
  remains `0`. These rules apply only to LOC, not security or catalogue counts.

Required boundary examples:

| Exact LOC | Visible callout |
|---:|---|
| 0 (verified) | `0` |
| 999 | `999` |
| 1,000 | `1K` |
| 62,598 | `62K` |
| 999,999 | `999K` |
| 1,000,000 | `1M` |
| 1,999,999 | `1M` |
| 2,000,000 | `2M` |

## Eight-panel content contract

Use these exact area keys and preserve all eight visible headings:

| Heading | Source-map key | Required content and interpretation |
|---|---|---|
| LINES OF CODE | `lines_of_code` | Execute the local LOC census when source roots are supplied; otherwise use a supplied LOC export. Display compact whole-unit K/M labels using the LOC rules above; preserve the exact integer in notes and the ledger. Report the definition: physical/logical, source-only/total, exclusions, and source scope. Separate application, generated, vendor and SSIS/configuration lines. Do not mix definitions or add overlapping repository totals. |
| STACK ANALYSED | `stack_analysed` | Evidence-backed languages, frameworks, runtimes, data stores, and versions where known. Describe the stack actually analysed, not a proposed target. |
| SUMMARY OF GHAS FINDINGS | `ghas_findings` | Three separately labelled rows: Code quality, Secret scanning, Code scanning. Each has its own source array and evidence/coverage status. Preserve reported severity and open/resolved scope when available. Do not merge overlapping CodeQL/code-quality/code-scanning populations into an invented total. |
| OTHER SECURITY FINDINGS | `other_security_findings` | Concise, source-attributed non-GHAS findings, such as supplied dependency or assessment results. Distinguish confirmed findings from potential issues, and avoid double-counting GHAS records. |
| SUMMARY OF APP CATALOGUE | `app_catalogue` | Exactly six labelled counts: Business rules, Data objects, Dependencies, Domain entities, Features, Integrations. Each category has its own source array. |
| OVERVIEW OF CLOUD BLOCKERS | `cloud_blockers` | The highest-priority source-supported blockers and, if space permits, their consequence. Distinguish blockers from advisory work. Do not claim cloud readiness or name a destination that is not supported by the brief. |
| Limitations in coverage | `coverage_limitations` | Supplied limitations plus gaps derived from the other areas: missing repositories, exclusions, stale/partial scans, inaccessible inputs, mismatched revisions, unresolved counts, or unknown coverage. |
| Tools used to modernise | `tools_used_to_modernise` | Tools demonstrably used, with their role. Distinguish assessment/scanning, code modernization, deck authoring, and planned tools. A report mentioning a tool does not prove it was executed; do not present recommendations as tools already used. |

Nested GHAS keys are `code_quality`, `secret_scanning`, and `code_scanning`.
Nested catalogue keys are `business_rules`, `data_objects`, `dependencies`,
`domain_entities`, `features`, and `integrations`.

### Counting and security semantics

- Prefer the user-designated authoritative machine-readable inventory for its
  scope. Verify the structure rather than assuming every YAML/JSON file uses
  the same schema. Do not count a Markdown view and its YAML registry twice.
- Count unique stable IDs within each category and scope. IDs such as `BR-001`
  can recur across applications; namespace them by application/component.
  Reconcile cross-component duplicates before presenting an application total.
- Dependencies and integrations are separate categories. Do not substitute
  parity totals, references, table rows, or integration counts for dependencies.
- Keep reported counts separate from derived counts. Record filters, exclusions,
  unsupported records, and disagreements in the ledger.
- `0` is allowed only when an applicable completed source explicitly reports
  zero, or a complete authoritative inventory yields zero by a recorded method.
  Absence of an export, an empty file, or no matching search result is not zero.
- Use explicit statuses such as `Not provided`, `Not assessed`, `Incomplete`,
  `Conflicting evidence`, and `Verified zero`, according to the evidence.
  `Not applicable` requires a source-supported reason or user confirmation.
- Never convert non-GHAS findings into GHAS findings. If a requested GHAS
  category is not covered by the supplied tooling, label it as not assessed.
- Secret scanning marked incomplete stays visibly `Incomplete`, even when the
  supplied partial scan has zero alerts. Do not hardcode that status when a
  complete scan is actually supplied.
- Never reproduce secret values, credentials, personal records, sensitive
  endpoints, or exploit payloads. Summarise counts, severity, coverage, and
  redacted identifiers. Review the ledger and notes for the same restrictions.
- Use evidence-backed severity labels and business language without inventing
  risk ratings or declaring the application secure.

## Fixed visual specification

Use widescreen 16:9, 13.333 x 7.5 inches. The reference's layout takes precedence
over generic advice to vary slide layouts, add icons, or choose a new palette.
Repeat this layout for every application; do not add a title slide or appendix.

- White background, slim full-height navy strip at the far left.
- Coral, letter-spaced `EXECUTIVE SUMMARY` eyebrow near the top left.
- Navy bold title: `<Application> - <Agency> - Page <n>`, without braces.
- Three columns of teal rectangular cards with thin dark borders and white
  text. Left: LOC, GHAS, other security. Centre: stack, app catalogue. Right:
  cloud blockers, coverage limitations, tools used.
- Default colours: navy `23265F`, coral `FF5964`, teal `196180`, border
  `0C3445`, white `FFFFFF`. Use six-digit hex values without `#`.
- Default fonts: Calibri for headings and Calibri Light for body, using
  compatible installed fonts if unavailable. Keep fonts consistent.

Card geometry, in inches, approximates the screenshot:

| Card | x | y | width | height |
|---|---:|---:|---:|---:|
| Lines of code | 0.72 | 1.65 | 3.35 | 1.14 |
| GHAS findings | 0.72 | 3.05 | 3.35 | 2.42 |
| Other security findings | 0.72 | 5.69 | 3.35 | 0.77 |
| Stack analysed | 4.58 | 1.65 | 4.91 | 1.14 |
| App catalogue | 4.58 | 3.05 | 4.91 | 3.41 |
| Cloud blockers | 9.82 | 1.65 | 3.01 | 1.25 |
| Coverage limitations | 9.82 | 3.35 | 3.01 | 1.25 |
| Tools used | 9.82 | 4.99 | 3.01 | 1.25 |

Place the eyebrow near `(0.60, 0.24)`, title near `(0.60, 0.72)`, and footer
below y=7.15. Use approximately 26 pt bold titles, 15-18 pt card headings,
14-17 pt body, and 9-10 pt footer. The reference's large empty labels are not a
requirement to leave populated cards empty.

Keep all eight headings visible. Centre short card headings and LOC callouts;
left-align populated lists. Show catalogue counts as six compact labelled rows.
Use short summaries, not paragraphs or raw file paths, in small cards. The
other-security card supports only a compact headline/status beneath its heading.
Record detailed findings and full citations in notes and the ledger, not extra
slides. Keep a visible incompleteness indicator when shortening partial results.

If text will not fit, first shorten wording without changing facts, then reduce
body size no lower than 14 pt. Do not remove a category, hide overflow, rasterise
text, or silently add slides. If readability still fails, ask for an approved
abbreviation or layout adjustment. Long titles may use two lines in the existing
header area, without colliding with cards.

Footer: agency/programme label on the left and compact source IDs on the right.
Assign source IDs in the ledger and resolve them to paths/sections in speaker
notes, grouped by panel. Include scan dates or cutoff qualifiers where needed.
Use only a user-confirmed programme label; otherwise use the agency alone.

## Build and output contract

Use PptxGenJS or the established local presentation toolchain. Generate native
editable shapes/text and speaker notes. Parameterise application/agency/data
and keep content separate from layout. Do not modify the existing decision-deck
builders or their dependency manifest merely to add this summary.

Write to the user-specified output directory, otherwise `deck/`. Choose a
filesystem-safe slug from the application name, or the confirmed collection
name for a multi-application deck. Ask before overwriting existing deliverables.
Use a generation-date suffix, distinct from evidence dates:

- `<slug>-Modernization-Executive-Summary-<date>.pptx`
- `build_<slug>_executive-summary_<date>.js` (or equivalent build script)
- `<slug>-executive-summary-source_<date>.json` (extracted content and provenance)
- `<slug>-executive-summary-qa_<date>.json` (content, integrity, and visual results)

The source ledger includes agency, scope, cutoff, build-input references, slide
order, all area statuses, exact LOC integers and their compact display labels,
displayed values, source references, counting and formatting methods, conflicts,
and redacted limitations. The build script reads that ledger and can reproduce
the deck. Do not deliver a script that depends on transient attachment paths or
absent helper files. Retain only required assets and reusable inputs.

## Required validation

1. Validate the input structure and resolve every source used. Reconcile every
   displayed number and qualifier against its ledger entry and source. For
   measured LOC, verify script success, supported-language scope, exclusions,
   file/component totals and the exact physical-line integer retained in notes
   and the ledger. For both measured and supplied LOC, verify that the visible
   callout equals the compact label derived from that integer. Test the build
   script's formatter against all boundary examples above and preserve the
   existing missing/incomplete/conflicting evidence statuses. Do not compare
   the abbreviated label directly to exact source totals or treat truncation
   as an evidence discrepancy.
2. Verify actual slide count equals application count, order matches the brief,
   and every slide includes all eight headings, the three GHAS rows, and the
   six catalogue labels, including when their values are unavailable.
3. Extract text and check for unexpanded placeholders, wrong agency/application
   carry-over, unsupported totals, duplicated findings, secret values, and
   missing incomplete-scan qualifiers.
4. Check PPTX package/XML integrity, valid shapes/colours, speaker notes, and
   successful opening with available presentation tooling. Check native element
   bounds and text fit; do not treat successful file creation as visual QA.
   Run `python3 deck/validate_executive_summary_package.py <output.pptx>` from
   the workspace root to check notes-master ordering and dedicated notes themes.
   A notes master must not share its theme part with slide/presentation parts.
   Where Microsoft PowerPoint is installed, open the generated output without
   Repair/content-removal prompts, save a test copy and reopen it. Record the
   version and actual results separately from XML/schema and LibreOffice checks.
   A repaired or converter-normalized copy is not proof that the builder's
   original output is compatible. If native testing is blocked or unavailable,
   record it as `not_run` and leave native PowerPoint compatibility unverified.
5. Render every slide locally and visually inspect it against the reference.
   Use one fresh read-only QA reviewer as required by the `pptx` skill. Its
   bounded task is to inspect rendered slides for clipping, overlap, excessive
   wrapping, poor contrast, misalignment, unreadable content, and format drift,
   not to re-assess customer evidence.
6. Fix discovered problems and re-render affected slides; follow the skill's
   fix-and-verify loop. Do not inherit the original agent's one-pass image cap
   or ship known defects merely because an inspection budget was reached.
7. Record actual pass/fail/not-run results and limitations in the QA JSON.
   Unavailable rendering or review is `not_run`, not `passed`; describe the
   blocker and mark the output unverified rather than claiming customer-ready
   status. Remove temporary render files after successful validation.

End with links to the presentation, build script, source ledger, and QA record;
the actual slide/application count; and a short statement of evidence gaps and
validation status. Do not claim a populated deck exists when only the agent or
an input template has been created.
