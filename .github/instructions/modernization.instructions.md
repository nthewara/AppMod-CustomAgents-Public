---
description: Shared conventions for assessment, code modernization, and infrastructure work — target stack, artifact ID scheme, output folder layout, and parity rules. Applies whenever working inside the assessment/ folder or generating modernization/Azure artifacts.
applyTo: "assessment/**,compiled-assessment/**,**/*.parity.yaml,**/*.assessment.yaml"
---

# Modernization program conventions

These rules are shared by the assessment and code-modernization agents and
applicable modernization skills. They make the assessment artifacts, the parity registry,
and the two modernization tracks consistent and machine-mergeable.

Generic orchestration must not impose application names, customers, domain
entities, output roots, technologies, or providers from a reference application.
Specialized skills may explicitly declare supported source/target technologies,
required dependencies, and illustrative examples. Those declarations define
applicability; they do not override the accepted application target.

Select implementation guidance using both observed source evidence and confirmed
target requirements, including architecture, data, and engineering standards.
Read its declared scope before use. A matching backend alone is insufficient if
the frontend or data guidance conflicts. Named skill dependencies are permitted;
do not rewrite an agent or introduce a routing framework to change migration paths.

## Project context and confirmed decisions

Before implementation, establish the following context with the user. Reuse
previously confirmed decisions rather than asking the same questions again.
Record confirmed decisions and their source in the selected assessment's
`architecture.md` or an explicitly linked, authorized decision record. Preserve
historical assessment-time statements rather than rewriting their provenance.

| Decision | Required context |
|---|---|
| Scope | Application name, source roots, repository boundaries, included components, and exclusions |
| Source system | Languages, frameworks, runtime versions, data stores, integrations, and hosting supported by evidence |
| Target architecture | Retained, replaced, retired, or rewritten components and their boundaries |
| Target stack | Languages, supported runtime versions, frameworks, UI libraries, and build tools |
| Identity and security | Authentication, authorization, trust boundaries, secrets, and compliance requirements |
| Data | Target stores, schema compatibility, migration, retention, and rollback requirements |
| Deployment | Cloud, on-premises, or hybrid destination; hosting, region, networking, and infrastructure tooling |

Inspect the source to determine the current architecture; do not assume it
matches a reference application. Distinguish observed facts, recommendations,
confirmed decisions, and unresolved questions.

If a choice is missing or conflicts with existing guidance, ask the user before
performing work that depends on it. Assessment may proceed for confirmed scope
while target decisions remain open. Do not scaffold an unconfirmed stack,
provision resources, or treat a recommendation as an approved target.

Provider- or framework-specific guidance applies only to components for which
that technology has been confirmed. Do not introduce replacement technologies
merely because a reusable agent, skill, or template assumes them.

### Optional modernization input manifest

When a modernization input manifest is supplied, use it to identify the primary
assessment, source path bases, selected profile and supplementary assessments.
Resolve its paths relative to the manifest directory; resolve assessment source
locators against that assessment's `source_path_base`, normalizing separators
for the host. Validate referenced paths, unique assessment identifiers and
cross-referenced registry IDs before dependent work. Surface malformed or
missing inputs; do not silently fall back to another assessment.

The manifest may also specify these optional implementation inputs:

| Field | Meaning |
|---|---|
| `implementation_skill` | Exact name of the migration skill to load and use after checking its declared source/target scope against observed source and accepted requirements |
| `output_root` | Modern application code root, resolved relative to the manifest directory; component paths are beneath this root unless separately agreed |
| `output_layout` | Confirmed solution and component paths for the selected implementation skill, resolved relative to `output_root`, not the manifest directory |

When `implementation_skill` is specified, report an unavailable or incompatible
skill and block dependent implementation rather than silently substituting
another skill. Discover compatible migration guidance only when this field is
absent. Reuse a specified `output_root` as the confirmed destination, but still
resolve component layout, repository boundaries and conflicting explicit inputs
before scaffolding. The destination need not exist yet; validate its resolved
location and existing contents without creating it during input discovery.
These inputs do not authorize implementation, overwriting existing files or deployment.

When `output_layout` is supplied, reuse it as the confirmed component layout.
For .NET API and Angular guidance, `solution` identifies the solution file,
`frontend` identifies the Angular workspace directory, and `api`, `application`,
`domain`, `infrastructure` and `api_tests` identify .NET project directories.
Other targets use only roles supported by their selected compatible guidance.
Resolve the output root first; validate non-empty relative paths, containment
within that root, distinct component directories and file/directory conflicts.
Report missing applicable roles or unsupported entries rather than substituting
template paths. Do not append implicit source, test or frontend directories.

For newly scaffolded .NET projects, the final directory segment supplies the
project name, matching `.csproj` filename and initial root namespace. Confirm a
valid Angular project/package name separately from its directory spelling.
An existing project's different filename or namespace is not permission to
rename it. If the mapping conflicts with existing code, report the discrepancy
and resolve reuse or separately authorized relocation before dependent work;
do not generate a second scaffold alongside it. When `output_layout` is absent,
retain the explicit component-layout confirmation workflow.

The primary assessment supplies canonical IDs and the parity matrix.
Supplementary assessments are evidence, not equivalent registries: inspect
declared cross-references for selected work, compare their evidence with source,
and report conflicts or scope differences before dependent implementation.
Do not merge, renumber or substitute IDs across assessments. Record input
identities and provenance as the manifest requires. If no input manifest is
present, retain the explicit-input workflow. Resolve conflicts between explicit
inputs and a manifest with the user rather than choosing silently.

## Target state package

A target state package defines the proposed technology stack, software
architecture, development standards, contracts, quality requirements, and
delivery constraints for modernization.

### Discovery and selection

Look for packages under `target-state/` at the workspace root. Each package
has a `profile.yaml` manifest identifying its version, target technologies,
and supporting documents.

Read the user-selected package before target-dependent planning or
implementation. If exactly one package exists, load it as the candidate;
loading does not constitute approval. If multiple packages exist and none
has been selected, ask the user to select one.

If no package exists, assessment may proceed. Implementation and deployment
still require confirmed target decisions in `assessment/architecture.md`;
a package file itself is optional.

### Package documents

Read the manifest first; resolve document paths relative to it. Use component,
phase, and activity metadata to load relevant documents or sections, not the
whole package. Source-only cataloguing normally needs only the manifest;
target planning needs applicable architecture and replacement requirements.
Links alone do not require loading linked documents. Expand context when task
scope or dependencies change. Activity routing narrows initial loading, not
requirement applicability; check all applicable requirements before completion.
Do not assume package files are automatically loaded as instructions.

Documents must distinguish mandatory requirements, recommendations,
examples, and unresolved decisions. Where practical, mandatory requirements
should have stable identifiers and explicit verification criteria.
`required: true` means the document must be available when applicable; it does
not make every recommendation in that document a mandatory requirement.

When a selected profile declares a `standards-index`, read the index and its
explicitly selected references relevant to the component and activity. An index
entry is a selection, not merely a link: load applicable references before
affected implementation or review. Resolve index links relative to the index.
Treat each entry according to its stated guidance/requirement status; adding a
file to a standards directory does not select or approve it automatically.
Check version compatibility, provenance and changes, record input identities,
and report conflicts, uncertain applicability or missing required references
before dependent work.
Apply this to any indexed area, including future integration patterns and work
on existing features, without hardcoding a fixed set of standards topics.

If a required document is missing, inaccessible, or ambiguous, report the
gap and stop only the work that depends on it. Do not invent its contents
or claim compliance without evidence.

### Confirmation and conflicts

Treat supplied packages as proposed requirements until their applicability
has been confirmed. Reuse recorded acceptance rather than asking again. An
accepted package may still contain missing values or unresolved decisions;
acceptance does not invent those inputs or prove compliance. An application-
specific acceptance is not approval as an organization-wide standard.

Reconcile the package with confirmed application decisions, applicable
organizational requirements, and legacy behavior. Surface conflicts for
resolution before dependent work; do not silently override requirements
or previously confirmed decisions.

Record the package path, version, source revision when available, accepted
requirements, deviations, and unresolved decisions in the selected assessment's
`architecture.md` or an authorized linked decision record; reference rather than
copy package content.

Package selection does not authorize changes to legacy behavior or resource
deployment. Obtain the approvals required for those actions separately.

### Implementation and verification

Use only agents, skills, templates, and scaffolding compatible with the
confirmed target and applicable standards. Their defaults must not introduce
conflicting technologies or architecture.

If compatible implementation guidance is unavailable, report the mismatch
and stop affected implementation rather than substitute another stack.

Include applicable package requirements in implementation planning and
validation. Use existing analyzers, architecture tests, contract tests, and
pipeline checks where available. Distinguish automated verification from
manual review and requirements not yet verified.

When the selected package changes, identify affected decisions, code, and
validation evidence. Reconcile those impacts before continuing; do not
silently treat earlier approval or test results as covering the new version.

## Output folder layout

Assessment outputs live under the selected assessment root. The following
`assessment/` layout is illustrative, not a required workspace-root location.
Target state packages are inputs; generated application code follows the
confirmed modern application layout.

```
assessment/
  overview.md                architecture.md         dependency-mapping.md
  business-logic.md          data-objects.md         domain-entities.md
  features.md                integrations.md
  registry/
    business-rules.yaml      data-objects.yaml        domain-entities.yaml
    features.yaml            integrations.yaml        dependencies.yaml
  parity/
    parity-matrix.md         parity-matrix.yaml       parity-tests.md
  diagrams/
    er-diagram.md            context-diagram.md
    architecture-current.md  architecture-target.md
```

Diagram files are Markdown (`.md`) with the diagram in a fenced ` ```mermaid `
block — never the raw `.mmd` extension.

Markdown files are the human-readable review surface. YAML files in `registry/`
and `parity/` are the machine-readable source of truth that the parity check and
both modernization tracks read and update. When the two disagree, the YAML wins;
regenerate the Markdown from YAML.

`overview.md` must **open with an executive summary** written for a C-level
reader / application owner (what the app is, who uses it, the business
capabilities, current vs target stack at a glance, modernization approach, and a
risk/effort read-out) **before** any deep-dive into counts, module maps, or
specific files.

Two planning artifacts sit alongside the five inventories:

- `architecture.md` (+ `diagrams/architecture-current.md` and
  `architecture-target.md`) — the **current** architecture and the **target**
  architecture the program is moving to, plus the cross-cutting concern shifts.
- `dependency-mapping.md` (+ `registry/dependencies.yaml`) — every legacy
  third-party package / framework dependency mapped to its modern replacement on
  the locked target stack.

These two are **planning context, not parity items** — they are *not* seeded
into `parity-matrix.yaml` (the parity bijection stays over `FEAT/ENT/DO/BR/INT`
only). Their job is to orient the reader and the two modernization tracks before
any code is written.

## Modern application output layout

Confirm the modern application root and component structure before scaffolding.
Prefer a consolidated output root for a single application when compatible with
the chosen architecture. Preserve agreed multi-repository or monorepo boundaries.
Do not require a frontend, API, solution file, or infrastructure folder when the
target does not use one.

The following is an illustrative layout, not a required technology structure:

```text
<ModernRoot>/
  <component>/
  tests/
  infrastructure/
```

Rules:

- Keep legacy application source read-only as the behavioral oracle. Assessment
  artifacts may be nested inside that source root; update authorized assessment
  and parity records without treating them as editable application source.
  Obtain explicit approval for any required changes to the legacy system.
- Do not overwrite existing work or mix generated application code into the
  assessment inventory.
- Follow confirmed naming, build, dependency management, and test conventions
  for the selected stack.
- Record `modern_artifact` paths relative to the workspace root. Paths must
  identify the actual files, not a placeholder such as `<ModernRoot>`.
- If implementation evidence lives in another repository, confirm how it is
  made locally accessible and recorded before populating artifact paths.
  Preserve repository and revision provenance.
- Do not change Git remotes, repository boundaries, or version-control metadata
  as part of scaffolding unless explicitly requested.

## Artifact ID scheme

Every extracted item gets a stable, unique ID. IDs are never reused or
renumbered once assigned — downstream tracks reference them.

| Prefix | Item | Source |
|---|---|---|
| `FEAT-###` | User-facing feature / scenario | controllers + views + JS screens |
| `ENT-###` | Domain entity (persisted) | `.Model` / `.DAL/Model` / DB tables |
| `DO-###` | Data object / DTO / ViewModel (transport, not persisted) | `ViewModel/` + JSON shapes |
| `BR-###` | Business rule / function logic | BLL managers + validation |
| `INT-###` | Integration / external dependency | auth, email, jobs, reports, web services |
| `DEP-###` | Third-party dependency / library (planning only) | `packages.config`, `PackageReference`, `Web.config` assemblies, `package.json` |

Zero-padded to 3 digits (`FEAT-001`). Cross-references between artifacts use the
ID, e.g. a feature lists the `ENT-###`, `BR-###`, and `INT-###` it touches.
`DEP-###` items live only in `dependencies.yaml` / `dependency-mapping.md`; they
are never seeded into the parity matrix.

## Track tagging

Each modern work item is tagged with the track that owns it:

- `track: code` — owned by `code-modernization`
- `track: azure` — infrastructure and hosting work; confirm its delivery owner separately.
- `track: shared` — needed by both (e.g. Entra ID auth contract).

## Parity status lifecycle

Every assessment item has exactly one parity status in `parity-matrix.yaml`:

```
NotStarted → InProgress → Implemented → Verified
```

Rules (enforced by the `modernization-parity-check` skill):

1. The assessment agent writes every item at `NotStarted`.
2. A modernization agent may advance an item to `InProgress` / `Implemented`.
3. An item may only reach **`Verified`** when a named, passing parity test
   exists for it (`parity_test` is
   `workspace/relative/test-file::test-name` and the test is green).
4. The program is **complete** only when every `FEAT/ENT/DO/BR/INT` item is
   `Verified`. Any unmapped legacy item is a coverage failure and blocks sign-off.
   Sign-off also requires all five behavior registries (including explicit
   empty registries), exact coverage-ledger population accounting, and a
   `parity-test-results.json` receipt tied to the clean source commit, matrix
   hash and test-file hashes. The receipt commit must be `HEAD`, or an ancestor
   of `HEAD` with no intervening changes except committing the receipt itself.
   The checker validates receipt structure and hashes; it does not execute tests
   or prove a runner claim is genuine. Retain the trusted CI run link/log as
   independent evidence.

### On-disk integrity (no phantom progress)

Status and artifact fields must reflect files that actually exist on disk —
never a planned or intended file.

- **No artifact without a file.** A `modern_artifact` value may only name a path
  that exists on disk *now*. Before writing it, the agent must confirm the file
  is present (e.g. read it / list the directory).
- **No `Implemented` without code.** An item is `Implemented` only when its
  modern code is on disk and the applicable build/type-check commands for the
  selected stack succeed.
- **No `Verified` without a green test.** An item is `Verified` only when its
  named `Parity_<ID>_<name>` test exists on disk **and passes** in a real test
  run using the selected stack's test runners. A test name recorded without a passing run
  is a violation. Sign-off must include the corresponding test-results receipt.
- **Reconcile on every run.** At the start of a modernization run, any entry
  whose `modern_artifact` / `parity_test` file is missing on disk is reset to
  `NotStarted` (or the highest status its on-disk evidence supports) before any
  new work is recorded.
  
## Authoring rules for agents & skills

- Ground every claim in a concrete legacy file path or an existing report row
  (`reports/Modernization-Analysis-Report_*.md`, `reports/backlog/*.csv`).
- Never invent behavior the legacy code does not show. If unknown, record it as
  an open question in the artifact, not as fact.
- Preserve legacy identifiers verbatim (including misspellings) when citing
  source files; map them to clean modern names in the modern artifact column.
- Do not produce filled analysis output unless an agent is explicitly run; the
  skills and templates are reusable scaffolding.
