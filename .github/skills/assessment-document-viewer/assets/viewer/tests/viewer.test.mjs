import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, writeFile, mkdir, symlink, rm, readFile, readdir } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { load } from 'cheerio';
import { createMarkdown, renderCsv, resolveReference, safeFile, rewriteLinks, addHeadingIds, sourceRoot, listFiles, hash, generatedRoot, prepareMermaid } from '../scripts/lib.mjs';

test('Markdown retains content, tables, links and diagrams, without treating code samples as diagrams', () => {
  const diagrams = [];
  const markdown = createMarkdown((source) => { diagrams.push(source); return 'image-id'; });
  const result = markdown.render('# Heading\n\n| A | B |\n|---|---|\n| one | two |\n\n[Link](a%20b.md#test)\n\n```mermaid\nflowchart LR\n A --> B\n```\n\n```text\nmermaid\n```\n');
  assert.match(result, /<h1>Heading<\/h1>/);
  assert.match(result, /<table>/);
  assert.match(result, /href="a%20b.md#test"/);
  assert.match(result, /data-viewer-diagram="image-id"/);
  assert.equal(diagrams.length, 1);
  assert.match(result, /class="language-text"/);
});

test('CSV preserves quoted commas, multiline fields, empty cells and escapes HTML', () => {
  const $ = load(renderCsv('name,description,empty\r\n"one,two","first\nsecond",\r\nthree,<script>alert(1)</script>,\r\n'));
  assert.equal($('tbody tr').length, 2);
  assert.equal($('tbody tr').first().find('td').first().text(), 'one,two');
  assert.equal($('tbody tr').first().find('td').eq(1).text(), 'first\nsecond');
  assert.equal($('tbody tr').first().find('td').eq(2).text(), '');
  assert.equal($('script').length, 0);
  assert.match($('tbody').text(), /<script>/);
  assert.match(renderCsv(''), /empty/);
});

test('Sequence labels escape statement separators without changing visible punctuation or existing entities', () => {
  const original = 'sequenceDiagram\nNote over A,B: Unknown; not verified; entity #59; and &amp;\nA->>B: Read; write\n%% comment; unchanged';
  const rendered = prepareMermaid(original);
  assert.match(rendered, /Unknown#59; not verified#59; entity #59; and &amp;/);
  assert.match(rendered, /A->>B: Read#59; write/);
  assert.match(rendered, /%% comment; unchanged/);
  assert.equal(prepareMermaid(rendered), rendered);
  assert.equal(prepareMermaid('flowchart LR\nA --> B;'), 'flowchart LR\nA --> B;');
});

test('References resolve relative to the original source, including spaces, fragments and nested folders', () => {
  assert.deepEqual(resolveReference('one/two/report.md', '../a%20b.md#some%20heading'), { path: 'one/a b.md', anchor: 'some heading' });
  assert.deepEqual(resolveReference('report.md', '../private.md'), { outside: true, path: '../private.md', anchor: '' });
  assert.equal(resolveReference('report.md', '#local'), null);
  assert.equal(resolveReference('report.md', 'https://example.com/a'), null);
  assert.equal(resolveReference('report.md', 'bad%ZZ.md'), null);
});

test('Internal navigation targets generated documents and original assets stay in the source folder', () => {
  const $ = load('<a href="../next%20file.md#section">Next</a><a href="../../missing.md">Missing</a><link rel="stylesheet" href="assets/report.css"><img src="../diagrams/hash.png">');
  rewriteLinks($, 'app/report.html', new Map([['next file.md', { id: 'target' }]]));
  assert.equal($('a').first().attr('href'), 'target.html#section');
  assert.equal($('a').first().attr('data-viewer-path'), 'next file.md');
  assert.equal($('a').last().attr('data-viewer-unavailable'), '../../missing.md');
  assert.equal($('link').attr('href'), '../../../source/app/assets/report.css');
  assert.equal($('img').attr('src'), '../diagrams/hash.png');
});

test('Heading IDs are stable, duplicate-safe and preserve authored anchors', () => {
  const $ = load('<h1 id="summary">Original</h1><h2>Summary</h2><h2>Summary</h2><h3>Data & contracts</h3>');
  const headings = addHeadingIds($);
  assert.deepEqual(headings.map((item) => item.id), ['summary', 'summary-1', 'summary-2', 'data-contracts']);
});

test('File resolution rejects traversal, directories and symlink escapes', async () => {
  const temporary = await mkdtemp(path.join(tmpdir(), 'assessment-viewer-test-'));
  try {
    await mkdir(path.join(temporary, 'public'));
    await writeFile(path.join(temporary, 'private.txt'), 'private');
    await writeFile(path.join(temporary, 'public', 'safe.txt'), 'safe');
    await symlink(path.join(temporary, 'private.txt'), path.join(temporary, 'public', 'link.txt'));
    assert.equal(await safeFile(path.join(temporary, 'public'), '../private.txt'), null);
    assert.equal(await safeFile(path.join(temporary, 'public'), 'link.txt'), null);
    assert.equal(await safeFile(path.join(temporary, 'public'), '.'), null);
    assert.equal(await safeFile(path.join(temporary, 'public'), 'missing.txt'), null);
    assert.ok(await safeFile(path.join(temporary, 'public'), 'safe.txt'));
  } finally {
    await rm(temporary, { recursive: true });
  }
});

test('Every source document is indexed, checksums match, and every diagram has PNG and SVG files', async () => {
  const manifestJs = await readFile(path.join(generatedRoot, 'manifest.js'), 'utf8');
  const manifest = JSON.parse(manifestJs.replace(/^window\.ASSESSMENTS = /, '').replace(/;\s*$/, ''));
  const files = await listFiles(sourceRoot);
  assert.deepEqual(manifest.documents.map((doc) => doc.path).sort(), files.sort());
  assert.deepEqual(
    (await readdir(path.join(generatedRoot, 'documents'))).sort(),
    manifest.documents.flatMap(({ id }) => [id + '.html', id + '.source.html']).sort(),
    'Generated previews must contain only current assessment documents'
  );
  assert.deepEqual(
    (await readdir(path.join(generatedRoot, 'diagrams'))).sort(),
    manifest.diagrams.flatMap(({ id }) => [id + '.png', id + '.svg']).sort(),
    'Generated images must contain only current assessment diagrams'
  );
  for (const doc of manifest.documents) {
    assert.equal(hash(await readFile(path.join(sourceRoot, doc.path))), manifest.sourceHashes[doc.path], doc.path);
    const rendered = await readFile(path.join(generatedRoot, 'documents', doc.id + '.html'), 'utf8');
    const $ = load(rendered);
    assert.equal($('.mermaid').length, 0, `Unconverted Mermaid in ${doc.path}`);
    assert.equal($('.viewer-diagram').length, doc.diagrams.length);
    const source = load(await readFile(path.join(generatedRoot, 'documents', doc.id + '.source.html'), 'utf8'));
    if (source('pre.source-code > code').length) {
      assert.equal(source('pre.source-code > code').text(), await readFile(path.join(sourceRoot, doc.path), 'utf8'),
        `Source preview changed text or line endings: ${doc.path}`);
    }
    const imports = $('script').toArray().map((node) => $(node).html()).join('\n');
    assert.doesNotMatch(imports, /import(?:\(|\s+mermaid\s+from\s+)['"]https:\/\/[^'"]*mermaid/);
  }
  for (const diagram of manifest.diagrams) {
    const png = await readFile(path.join(generatedRoot, 'diagrams', diagram.id + '.png'));
    const svg = await readFile(path.join(generatedRoot, 'diagrams', diagram.id + '.svg'), 'utf8');
    assert.equal(png.subarray(0, 8).toString('hex'), '89504e470d0a1a0a');
    assert.match(svg, /<svg/);
    assert.ok(png.length > 1000, diagram.id);
  }
});
