# Single-file assessment viewer operating guide

## Only one published file

The skill publishes exactly one standalone HTML at the selected output filename.
It embeds a compressed payload containing:

| Embedded information | Purpose |
|---|---|
| Document metadata, complete search text and source hashes | Navigation, search, provenance and integrity. |
| Rendered previews and escaped source views | Read all supported document formats locally. |
| Exact source bytes, including binary files | Download originals without the source folder. |
| PNG and SVG diagram pairs | Reliable rendering, zoom and image exports without Mermaid at runtime. |
| CSS, scripts and report styles | Complete offline UI with no supporting files. |

Internal scripts, manifests, intermediate images, package files and dependencies
are temporary implementation details, **not additional deliverables**.
The public builder always validates before publishing and cleans its temporary
directory on success or failure. Only the chosen output is replaced on refresh.
It never deletes unrelated siblings or an earlier folder-based viewer.

## Build and refresh

Run the skill's `scripts/build.mjs` with `--source`, `--output` ending in `.html`,
and optional `--title`, `--workspace`, `--install-browser`. The output must be
outside the source tree. No project scaffolding, server command, manual npm step
or output configuration file is needed.

Each invocation creates a private temporary workspace, installs its locked
dependencies, renders, exports and validates. Browser binaries may remain in
Playwright's normal machine cache, but no dependencies or build files are written
beside the deliverable.

Refresh by rerunning that same command. Deleted source files disappear from all
embedded views, search and downloads. If their unique diagrams are no longer used,
those image assets disappear too. No old payload is merged into a new build.

An existing generated standalone file is recognized by its embedded-data/runtime
signature. Unrelated files, directories and symlink outputs are rejected. A failed
render, test, source-integrity check or concurrent output change must not replace
the previous working HTML. The replacement is staged only after validation.

## Offline runtime

- Open the published HTML directly. Move, rename or share only that file.
- A current browser locally expands the gzip payload using `DecompressionStream`.
  Unsupported browsers show an explicit error, not an empty success-shaped page.
- Each preview is a locally created Blob, inside a sandboxed iframe. The iframe
  does not receive `allow-same-origin`; do not weaken that boundary.
- Images/styles are embedded, avoiding opaque-origin `file://` restrictions.
- Preview navigation replaces iframe history entries, so browser Back/Forward
  follows document routes rather than getting stuck on hidden frame navigations.
- **Download** saves original bytes unchanged. **New tab** opens the same portable
  HTML at the chosen document route, not a source path or dependency-sensitive raw
  HTML report.
- Original HTML downloads may still contain their original relative/CDN references;
  use the rendered view for fully offline reading.
- External reference links remain explicit user actions. No automatic external
  resource, font, rendering API or telemetry request is permitted.
- JSON/YAML/source formats are shown verbatim; CSV is tabular. PDFs and unsupported
  binaries have explicit original downloads, not a pretend native-format preview.
- Source views encode carriage returns as character references at each HTML
  parsing boundary, preserving CRLF and mixed line endings in the displayed text.

## Rendering lessons

- Mermaid runs only at build time, via loopback and local npm assets. Serve `.mjs`
  as JavaScript to avoid initialization timeouts.
- Render actual PNG and SVG images and confirm the PNGs decode. Inspect a
  representative diagram visually; an SVG tag alone does not establish correctness.
- Escape semicolons in sequence labels only in rendering copies. `#59;` preserves
  visible punctuation and existing entities; originals remain byte-for-byte intact.
- Preserve non-Mermaid report scripts such as tabs and filtering controls.
- Guard report tooltip code that receives document-level mouse events before
  calling Element methods. Apply adaptations only to generated previews.
- Heading navigation must activate hidden report tabs and open collapsed details.
- Missing/out-of-scope document links show a notice. Never fetch unrelated local
  paths or expose a repository-wide server to make them work.
- Store identical diagram assets once and substitute their image data only when
  a preview opens. Compress the payload; do not discard evidence to reduce size.

## Integrity and testing

The builder snapshots all source paths/bytes, including hidden metadata, before
work and rechecks them before publication. Hidden files are not documents in the
index. Source symlinks/special files cause an explicit error.

Validation copies only the HTML into an otherwise empty directory, opens it using
`file://`, checks every document and image, verifies original/source fidelity and
downloads, and rejects supporting-file/network requests and JavaScript errors.
Tests derive categories, formats and paths from the current source. Empty sources
remain valid empty libraries. Do not hardcode a prior application's document count.

The maintenance workflow test also proves source-deletion refresh, failed-build
preservation, unchanged unrelated siblings and temporary-directory cleanup.

## Post-run reflection

1. Is there exactly one new/replaced deliverable, the requested HTML?
2. Did source paths/bytes remain unchanged and unrelated sibling files survive?
3. Did an isolated copy work without the source, dependencies or supporting assets?
4. Were every preview/image, original downloads and report controls validated?
5. Did refresh remove deleted documents and unused images from the embedded payload?
6. Did failure preserve the last working HTML and clean temporary build files?
7. Did custom labels and paths with spaces/special characters work?
8. Does a new regression belong in the bundled tests rather than a one-off note?

Keep only reusable lessons. Never bundle real assessment content or exports into
this skill.
