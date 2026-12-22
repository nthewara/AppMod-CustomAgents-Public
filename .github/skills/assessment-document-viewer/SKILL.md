---
name: assessment-document-viewer
description: 'Use this skill whenever the user asks to create, rebuild, refresh or reuse an assessment HTML viewer, document library or Mermaid diagram atlas. Produce ONLY one self-contained standalone HTML file with all documents, exact original downloads, search, navigation and embedded Mermaid PNG/SVG images. Build and verify in temporary storage; never deliver supporting folders, scripts, manifests or dependencies. Triggers include "single HTML", "standalone assessment viewer", "view all assessment documents", "generate images for Mermaid", "update assessments-viewer" and "offline assessment browser". Not for editing evidence or publishing documents externally.'
argument-hint: '[source-folder] [output-file.html]'
user-invocable: true
---

# Assessment Document Viewer - Single HTML Only

Create or refresh **one portable HTML file** without changing source documents.
Use the bundled, tested builder. Never scaffold a folder-based viewer for the user.
Copy this entire skill folder into another repository's `.github/skills/` to reuse it.

## Deliverable contract

The only deliverable is the selected `.html` file, normally
`assessments-viewer/assessments-standalone.html`. It must contain:

- Every non-hidden source document, with rendered and source views.
- Exact original-file bytes for downloads, including binary attachments.
- Locally generated Mermaid PNG/SVG images, with an atlas, zoom and downloads.
- Search index, folder navigation, styles and scripts.

The reader copies **only this file** and opens it offline. No source folder, image
folder, CDN, server, Node.js or npm installation is required to read it.
Do not deliver `index.html` plus supporting assets, ZIPs, package manifests,
configuration, tests, build reports or `node_modules`. Internal build files belong
only in temporary storage and are cleaned up on both success and failure.

## Prerequisites

- **Builder:** Node.js 22+, npm and permission to read the source/write the HTML.
- **Image generation and validation:** local Chrome/Edge, `CHROME_PATH` pointing
  to Chromium, or Playwright Chromium installed with `--install-browser`.
- **Reader:** current Chrome, Edge, Firefox or Safari with `DecompressionStream`
  support. Compressed data is unpacked locally, not fetched.
- No MCP server, cloud account or authentication is needed.
- npm registry access is used for dependency installation only; browser installation
  may require network access. Never upload documents or render diagrams remotely.

## Workflow

### 1. Establish paths

Use the source/output named by the user. When unambiguous, default to source
`Assessments` and output `assessments-viewer/assessments-standalone.html`.
The output is a **filename**, not a viewer project directory. Keep it outside the
source tree so generated HTML is not indexed as evidence on a future run.

Inspect applicable repository instructions and the working tree. Never edit
assessment contents, restore intentionally deleted documents or alter unrelated
work. Do not remove an earlier folder-based viewer unless separately requested.
If the output conflicts with unrelated work, ask for a different filename.

### 2. Run the single-file builder

Run the [builder](./scripts/build.mjs) using its absolute skill path, from the
target workspace:

```sh
node "<skill-directory>/scripts/build.mjs" \
  --source "./Assessments" \
  --output "./assessments-viewer/assessments-standalone.html" \
  --title "Assessment Library" \
  --workspace "Document workspace"
```

Replace paths and labels with the user's context. If Chrome/Edge/Chromium is not
available, add `--install-browser`, or set `CHROME_PATH` to an installed executable.
Use `--help` for the supported arguments. There is no folder-output or serve mode.

The builder automatically:

1. Validates paths and refuses source/output overlap, symlink outputs and unrelated
   existing files. Existing generated standalone exports can be refreshed.
2. Hashes source paths/bytes, including hidden metadata, without changing them.
3. Creates a private temporary build directory and copies only the internal
   [implementation template](./assets/viewer/) into it.
4. Installs the template's locked dependencies in that temporary directory.
5. Indexes documents, renders Mermaid locally, embeds all originals and assets,
   deduplicates diagram images and compresses the complete payload into one HTML.
6. Runs unit checks and browser checks on an isolated copy with no supporting files.
7. Rechecks source integrity and concurrent output changes, then atomically
   publishes only the requested HTML.
8. Removes its temporary build files and dependency installation in all cases.

Do not manually copy the template or generated subdirectories into the output.
Do not skip validation, keep failed partial exports or expose build files as
deliverables. A failed build must preserve an existing working HTML.

### 3. Refresh after source changes

Rerun the same builder command with the current source and the same output file.
It rebuilds from the current file list, so removed documents, image references,
search entries and obsolete embedded assets disappear from the new HTML.

Do not copy an old index forward, recreate deleted evidence or edit source-authored
links. Missing/out-of-scope targets show an explicit notice in the generated view.
Only the selected generated HTML is replaced; unrelated sibling files are preserved.

### 4. Verify and open

Require a successful builder exit: its tests verify every preview and image,
exact original downloads, source fidelity, search/filter navigation, links, history,
new tabs, mobile layout and offline independence. Counts and filenames come from
the current source, not a previous application or customer.

Open the **published output HTML**, not an internal temporary preview. Inspect a
representative architecture/sequence image and exercise custom HTML report filters
when present. Do not start a server. Confirm no source content changed.

### 5. Report one result

Return a concise link to the single HTML, its approximate size, current document
and unique-diagram counts, and validation/source-preservation outcome.

Example: "Created the standalone HTML: 12 documents, 4 diagrams. Verified offline
with no supporting files; source unchanged. Copy only this HTML to share it."

## Error handling

| Failure | Required action |
|---|---|
| Output inside source, symlink or unrelated file | Stop; select a safe HTML filename. Never overwrite unrelated work. |
| Source missing, restricted or unreadable | Report the exact error. Never bypass exclusions or substitute content. |
| npm packages/browser missing | Follow the locked install or browser instructions and retry. Do not deliver a dependency folder. |
| Invalid Mermaid syntax | Report the document and diagram number. Never edit the original, silently omit it or use a remote renderer. |
| Missing stylesheet/image | Fail explicitly; identify the source reference and seek a correction or approved viewer-only adaptation. |
| Source/output changes during the build | Do not publish; retry against stable inputs without overwriting concurrent work. |
| Standalone validation fails | Fix and rerun. Keep the existing output intact; no partial or folder-based fallback. |
| Large HTML file | Report its size honestly. Keep all requested information; do not silently drop documents or images. |

## Post-Run Reflection

Apply the [reflection checklist](./references/OPERATING_GUIDE.md#post-run-reflection).
Improve reusable rendering/path behavior with regression tests when needed.
Never put customer evidence, generated exports or credentials into the skill.
This workspace has no shared skill-core protocol or plugin manifest to update.

## Resources (load on demand)

| Resource | Purpose |
|---|---|
| [Builder](./scripts/build.mjs) | Single-file-only entry point; temporary build, validation, atomic publish and cleanup. |
| [Internal template](./assets/viewer/) | Implementation only; never scaffold or deliver it as a user project. |
| [Operating guide](./references/OPERATING_GUIDE.md) | Runtime behavior, rendering constraints, integrity and troubleshooting. |
| [Path guard tests](./tests/build.test.mjs) | Run with `node --test` to check CLI/source/output safeguards. |
| [Portable workflow test](./tests/portable-workflow.mjs) | Run with `node` to verify one-file output, refresh, failed-build preservation, cleanup and empty sources. |
