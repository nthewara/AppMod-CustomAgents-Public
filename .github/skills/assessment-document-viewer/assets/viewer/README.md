# Internal standalone HTML builder

This directory is an **internal implementation template**, not a folder-based
viewer to scaffold or deliver to a user.

Use the skill's `scripts/build.mjs` entry point. It copies this template into a
private temporary directory, writes internal source/title/workspace settings,
installs the lockfile dependencies, builds and validates, publishes **only one
HTML file**, then deletes the temporary directory.

Internal commands, run automatically by that entry point:

- `npm ci`: restore locked build-time dependencies.
- `npm run browser:install`: optional Playwright browser setup.
- `npm run build`: render documents/diagrams and pack `assessments-standalone.html`.
- `npm test`: parser, integrity and intermediate-output checks.
- `npm run test:browser`: isolate the HTML, check every preview/image and verify
  offline behavior, original downloads, search, navigation, history and report tabs.

Readers need only the resulting HTML and a current browser supporting
`DecompressionStream`. They never need this template, Node.js, a server, the
source folder or generated supporting assets. There is no serve/start mode.
