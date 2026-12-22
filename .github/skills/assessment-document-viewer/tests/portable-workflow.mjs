import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtemp, mkdir, writeFile, readFile, readdir, unlink, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { gunzipSync } from 'node:zlib';

const temporary = await mkdtemp(path.join(tmpdir(), 'viewer-single-workflow-'));
const source = path.join(temporary, 'Evidence #1 & notes');
const outputDirectory = path.join(temporary, 'Published library');
const output = path.join(outputDirectory, 'Evidence #1.html');
const jobs = path.join(temporary, 'Build scratch');
const builder = fileURLToPath(new URL('../scripts/build.mjs', import.meta.url));
const digest = (buffer) => createHash('sha256').update(buffer).digest('hex');
function run(expectSuccess = true) {
  const result = spawnSync(process.execPath, [
    builder, '--source', source, '--output', output, '--title', 'Evidence Library', '--workspace', 'Reusable workspace'
  ], {
    cwd: temporary, encoding: 'utf8', stdio: 'pipe', timeout: 240000,
    env: { ...process.env, TMPDIR: jobs, TMP: jobs, TEMP: jobs }
  });
  if (result.stdout) process.stdout.write(result.stdout);
  if (result.stderr) process.stderr.write(result.stderr);
  if (result.error) throw result.error;
  if (expectSuccess) assert.equal(result.status, 0, 'Standalone build failed');
  else assert.notEqual(result.status, 0, 'Invalid source must not publish a new output');
}
async function bundle() {
  const html = await readFile(output, 'utf8');
  const encoded = html.match(/<script type="application\/octet-stream" id="assessment-data">([^<]+)<\/script>/)?.[1];
  assert.ok(encoded, 'Output must be a complete standalone HTML');
  return JSON.parse(gunzipSync(Buffer.from(encoded, 'base64')).toString('utf8'));
}
async function cleanOutput() {
  assert.deepEqual((await readdir(outputDirectory)).sort(), ['Evidence #1.html', 'keep.txt']);
  assert.equal(await readFile(path.join(outputDirectory, 'keep.txt'), 'utf8'), 'Unrelated sibling must survive.\n');
  const leftovers = (await readdir(jobs)).filter((name) =>
    /^(assessment-viewer-build-|assessment-single-file-|assessment-viewer-test-)/.test(name));
  assert.deepEqual(leftovers, [], 'Owned temporary build/dependency directories must be cleaned');
}

try {
  await mkdir(path.join(source, 'Application notes/assets'), { recursive: true });
  await mkdir(outputDirectory);
  await mkdir(jobs);
  await writeFile(path.join(outputDirectory, 'keep.txt'), 'Unrelated sibling must survive.\n');
  const fixtures = new Map([
    ['overview.md', '# Evidence overview\n\nLocal evidence library.\n\n[Architecture](Application%20notes/architecture.md#current-system)\n\n[Missing evidence](removed.md)\n'],
    ['Application notes/architecture.md', '# Current system\n\n```mermaid\nflowchart LR\n  A["Input evidence"] --> B["Assessment report"]\n```\n'],
    ['Application notes/sequence.md', '# Review sequence\n\n```mermaid\nsequenceDiagram\n  participant A as Reviewer\n  participant B as Library\n  Note over A,B: Local; source-preserving\n  A->>B: Read; inspect\n```\n'],
    ['Application notes/report.html', '<!doctype html><html lang="en"><head><title>Evidence report</title><link rel="stylesheet" href="assets/report.css"></head><body><h1>Evidence report</h1><button class="tab-btn" data-tab="intro">Overview</button><button class="tab-btn" data-tab="diagram">Architecture</button><section class="tab-panel" id="intro"><h2>Overview</h2><a href="../overview.md">Library overview</a></section><section class="tab-panel" id="diagram" style="display:none"><h2>Architecture</h2><pre class="mermaid">flowchart LR\n A["Input evidence"] --> B["Assessment report"]</pre></section><script>document.querySelectorAll("[data-tab]").forEach(button=>button.addEventListener("click",()=>{document.querySelectorAll(".tab-panel").forEach(panel=>{panel.style.display=panel.id===button.dataset.tab?"block":"none";});}));</script></body></html>'],
    ['Application notes/assets/report.css', 'body { color: #234; background: #fff; } h1 { font-family: Georgia, serif; }'],
    ['findings.csv', '\uFEFFid,description\r\n1,"Evidence, not assumptions"\r\n2,"Multiline\nfield"\r\n3,"Carriage\rreturn & <source>"\r\n'],
    ['inventory.json', '{"evidence":"local","status":"reviewed"}\n'],
    ['registry.yaml', 'items:\n  - id: ITEM-001\n    status: reviewed\n'],
    ['attachment.bin', Buffer.from([0, 1, 2, 255, 13, 10])],
    ['.hidden-metadata', 'Not a document.\n']
  ]);
  for (const [relative, value] of fixtures) await writeFile(path.join(source, relative), value);
  const initialHashes = new Map([...fixtures].map(([relative, content]) => [relative, digest(content)]));
  run();
  await cleanOutput();
  const first = await bundle();
  assert.equal(first.manifest.documents.length, 9);
  assert.ok(first.manifest.diagrams.length >= 2);
  assert.equal(first.manifest.title, 'Evidence Library');
  for (const [relative, expected] of initialHashes) {
    assert.equal(digest(await readFile(path.join(source, relative))), expected, `Source modified: ${relative}`);
  }
  const removed = first.manifest.documents.find((doc) => doc.path.endsWith('sequence.md'));
  const obsoleteDiagram = removed.diagrams[0].id;
  await unlink(path.join(source, removed.path));
  run();
  await cleanOutput();
  const refreshed = await bundle();
  assert.equal(refreshed.manifest.documents.length, 8);
  assert.ok(!refreshed.manifest.documents.some((doc) => doc.path === removed.path));
  assert.ok(!refreshed.manifest.diagrams.some((diagram) => diagram.id === obsoleteDiagram));
  assert.ok(!refreshed.assets[`originals/${removed.id}`]);
  assert.ok(!refreshed.assets[`generated/documents/${removed.id}.html`]);
  assert.ok(!refreshed.assets[`generated/documents/${removed.id}.source.html`]);
  assert.ok(!refreshed.assets[`generated/diagrams/${obsoleteDiagram}.png`]);
  assert.ok(!refreshed.assets[`generated/diagrams/${obsoleteDiagram}.svg`]);
  const beforeFailure = digest(await readFile(output));
  await writeFile(path.join(source, 'invalid.md'), '# Invalid diagram\n\n```mermaid\nflowchart LR\nA -->\n```\n');
  run(false);
  assert.equal(digest(await readFile(output)), beforeFailure, 'Failure must preserve the previous working HTML');
  await cleanOutput();
  await unlink(path.join(source, 'invalid.md'));
  for (const [relative, expected] of initialHashes) {
    if (relative !== removed.path) assert.equal(digest(await readFile(path.join(source, relative))), expected);
  }
  for (const relative of fixtures.keys()) {
    if (!relative.startsWith('.') && relative !== removed.path) await unlink(path.join(source, relative));
  }
  run();
  await cleanOutput();
  const empty = await bundle();
  assert.equal(empty.manifest.documents.length, 0);
  assert.equal(empty.manifest.diagrams.length, 0);
  assert.deepEqual(empty.assets, {});
  console.log('Single-file workflow passed: only HTML published, exact/binary downloads, offline use, refresh, failed-build preservation, unchanged siblings, empty source and temporary cleanup.');
} finally {
  await rm(temporary, { recursive: true });
}
