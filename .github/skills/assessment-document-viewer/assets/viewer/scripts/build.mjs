import { readFile, writeFile, mkdir, stat, readdir, unlink } from 'node:fs/promises';
import { createServer } from 'node:http';
import path from 'node:path';
import { load } from 'cheerio';
import {
  root, sourceRoot, generatedRoot, listFiles, hash, escape, encodePath,
  createMarkdown, renderCsv, addHeadingIds, rewriteLinks, extractText,
  launchBrowser, safeFile, mimeTypes, prepareMermaid, config
} from './lib.mjs';

const imageDirectory = path.join(generatedRoot, 'diagrams');
const documentDirectory = path.join(generatedRoot, 'documents');
await mkdir(imageDirectory, { recursive: true });
await mkdir(documentDirectory, { recursive: true });
const bridge = await readFile(path.join(root, 'frame.js'), 'utf8');
const documentStyles = await readFile(path.join(root, 'document.css'), 'utf8');
const diagramStyles = await readFile(path.join(root, 'diagram.css'), 'utf8');
const { version: mermaidVersion } = JSON.parse(await readFile(path.join(root, 'node_modules/mermaid/package.json'), 'utf8'));
const files = await listFiles(sourceRoot);
const documents = new Map();
const diagrams = new Map();
const sourceHashes = {};
const previews = new Map();
const mimeImages = new Set(['png', 'jpg', 'jpeg', 'gif', 'svg', 'webp']);
const textExtensions = new Set(['md', 'markdown', 'html', 'htm', 'json', 'yaml', 'yml', 'csv', 'css', 'py', 'txt', 'xml', 'log', 'mmd', 'mermaid']);

for (const relative of files) {
  const buffer = await readFile(path.join(sourceRoot, relative));
  const info = await stat(path.join(sourceRoot, relative));
  const extension = path.extname(relative).slice(1).toLowerCase();
  sourceHashes[relative] = hash(buffer);
  documents.set(relative, {
    id: hash(relative).slice(0, 20), path: relative, name: path.posix.basename(relative),
    extension, category: relative.includes('/') ? relative.split('/')[0] : 'Programme',
    application: relative.split('/').length > 2 ? relative.split('/')[1] : '',
    size: info.size, modified: info.mtime.toISOString(),
    source: textExtensions.has(extension) ? buffer.toString('utf8') : null
  });
}

function registerDiagram(source) {
  const renderSource = prepareMermaid(source);
  const id = hash(mermaidVersion + ':png-v1:' + renderSource);
  if (!diagrams.has(id)) diagrams.set(id, {
    id, source: renderSource, occurrences: [],
    renderingNotes: source === renderSource ? [] : ['Label semicolons escaped for Mermaid; visible text and source file unchanged.']
  });
  return id;
}

function wrapper(title, body) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${escape(title)}</title><style>${documentStyles}</style></head><body><main class="document">${body}</main></body></html>`;
}

for (const document of documents.values()) {
  const { source, extension } = document;
  let html;
  if (extension === 'html' || extension === 'htm') html = source;
  else if (extension === 'md' || extension === 'markdown') html = wrapper(document.name, createMarkdown(registerDiagram).render(source));
  else if (extension === 'mmd' || extension === 'mermaid') html = wrapper(document.name, `<div data-viewer-diagram="${registerDiagram(source)}"></div>`);
  else if (extension === 'csv') html = wrapper(document.name, renderCsv(source));
  else if (mimeImages.has(extension)) html = wrapper(document.name, `<img class="standalone-image" src="../../../source/${encodePath(document.path)}" alt="${escape(document.name)}">`);
  else if (extension === 'pdf') html = wrapper(document.name, '<p>Use <strong>Download</strong> to save this PDF and open it in your PDF reader.</p>');
  else if (source !== null) html = wrapper(document.name, `<pre class="source-code"><code>${escape(source)}</code></pre>`);
  else html = wrapper(document.name, '<p>This file does not have a browser preview. Use <strong>Download</strong> to open the original in its associated application.</p>');
  const $ = load(html);
  $('base').remove();
  $('.mermaid,pre > code.language-mermaid').each((index, element) => {
    const node = $(element);
    const id = registerDiagram(node.text());
    const target = element.tagName === 'code' ? node.parent() : node;
    target.replaceWith(`<div data-viewer-diagram="${id}"></div>`);
  });
  document.diagrams = [];
  $('[data-viewer-diagram]').each((index, element) => {
    const id = $(element).attr('data-viewer-diagram');
    const diagram = diagrams.get(id);
    const number = index + 1;
    const heading = $(element).prevAll('h1,h2,h3,h4').first().text().trim() || `Diagram ${number}`;
    const figureId = `viewer-diagram-${number}`;
    diagram.occurrences.push({ path: document.path, number, title: heading, anchor: figureId });
    document.diagrams.push({ id, title: heading, anchor: figureId });
    $(element).replaceWith(`<figure class="viewer-diagram" id="${figureId}"><button type="button" class="viewer-diagram-open" data-viewer-image="${id}" aria-label="Enlarge ${escape(heading)}"><img src="../diagrams/${id}.png" alt="${escape(heading)}" loading="lazy"></button><figcaption>${escape(heading)} <span>Generated Mermaid image</span> <a href="../diagrams/${id}.png" data-viewer-download="${id}" data-format="png" download="${id}.png">PNG</a> <a href="../diagrams/${id}.svg" data-viewer-download="${id}" data-format="svg" download="${id}.svg">SVG</a></figcaption></figure>`);
  });
  // Keep the reports' own navigation and filters, but remove their CDN dependency.
  $('script').each((index, element) => {
    const node = $(element);
    let script = node.html() || '';
    script = script.replace(/import\s+mermaid\s+from\s+['"]https:\/\/[^'"]*\/mermaid[^'"]*['"];?/g,
      'const mermaid = window.__viewerMermaid;');
    script = script.replace(/import\(['"]https:\/\/[^'"]*\/mermaid[^'"]*['"]\)/g,
      'Promise.resolve({ default: window.__viewerMermaid })');
    if (script !== node.html()) {
      node.removeAttr('type');
      node.text(script);
    }
  });
  document.headings = addHeadingIds($);
  document.title = $('h1').first().text().trim() || $('title').text().trim() || document.name;
  document.searchText = extractText($.html()).toLowerCase();
  document.excerpt = document.searchText.slice(0, 240);
  rewriteLinks($, document.path, documents);
  for (const element of $('link[rel="stylesheet"][href]').toArray()) {
    const node = $(element);
    const href = node.attr('href');
    if (!href.startsWith('../../../source/')) continue;
    const relative = decodeURIComponent(href.slice('../../../source/'.length));
    const file = await safeFile(sourceRoot, relative);
    if (!file) throw new Error(`Missing report stylesheet in ${document.path}: ${relative}`);
    const style = $('<style></style>').attr('data-viewer-original', relative).text(await readFile(file, 'utf8'));
    node.replaceWith(style);
  }
  $('meta[http-equiv="Content-Security-Policy"]').remove();
  $('head').prepend(`<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'self' 'unsafe-inline' file:; img-src 'self' file: data:; font-src 'self' file: data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"><script>window.__viewerMermaid = { initialize() {}, run() { return Promise.resolve(); } };</script>`);
  $('head').append($('<style></style>').text(diagramStyles));
  $('body').append(`<script>${bridge}</script>`);
  previews.set(document.id, $.html());
  const raw = source === null ? '<p>Source view is unavailable for binary files. Download the original instead.</p>' : `<pre class="source-code"><code>${escape(source).replace(/\r/g, '&#13;')}</code></pre>`;
  const sourcePage = load(wrapper(document.name + ' - source', raw));
  sourcePage('body').append(`<script>${bridge}</script>`);
  // Encode carriage returns at each HTML boundary to prevent newline normalization.
  await writeFile(path.join(documentDirectory, document.id + '.source.html'), sourcePage.html().replace(/\r/g, '&#13;'));
}

let rendered = 0;
const pending = [];
for (const diagram of diagrams.values()) {
  try {
    const sizes = await Promise.all(['png', 'svg'].map((ext) => stat(path.join(imageDirectory, `${diagram.id}.${ext}`))));
    if (sizes.some((info) => info.size === 0)) pending.push(diagram);
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    pending.push(diagram);
  }
}

if (pending.length) {
  const vendorRoot = path.join(root, 'node_modules/mermaid/dist');
  const server = createServer(async (request, response) => {
    try {
      if (request.url === '/') {
        response.setHeader('Content-Type', 'text/html');
        response.end('<!doctype html><html><head><style>body{margin:0;background:#fff}#diagram{display:inline-block;padding:24px}svg{display:block;max-width:none!important}</style></head><body><div id="diagram"></div><script type="module">import mermaid from "/mermaid.esm.min.mjs";mermaid.initialize({startOnLoad:false,securityLevel:"strict",theme:"default",htmlLabels:false,flowchart:{htmlLabels:false,useMaxWidth:false},sequence:{useMaxWidth:false},er:{useMaxWidth:false},maxTextSize:200000});window.mermaid=mermaid;</script></body></html>');
        return;
      }
      const file = await safeFile(vendorRoot, decodeURIComponent(request.url.slice(1)));
      if (!file) { response.writeHead(404).end(); return; }
      response.setHeader('Content-Type', mimeTypes[path.extname(file)] || 'application/octet-stream');
      response.end(await readFile(file));
    } catch (error) {
      console.error(error);
      response.writeHead(500).end('Diagram renderer failed.');
    }
  });
  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });
  let browser;
  try {
    browser = await launchBrowser();
    const page = await browser.newPage({ viewport: { width: 1800, height: 1000 }, deviceScaleFactor: 2 });
    page.on('pageerror', (error) => console.error('Diagram browser error:', error.message));
    page.on('request', (request) => {
      if (!request.url().startsWith(`http://127.0.0.1:${server.address().port}/`)) {
        console.error(`Unexpected diagram resource request: ${request.url()}`);
      }
    });
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
    await page.waitForFunction(() => Boolean(window.mermaid));
    for (const diagram of pending) {
      const result = await page.evaluate(async ({ id, source }) => {
        const container = document.getElementById('diagram');
        container.replaceChildren();
        try {
          const { svg } = await window.mermaid.render('m' + id, source);
          container.innerHTML = svg;
          await document.fonts.ready;
          return { svg };
        } catch (error) {
          return { error: error.message };
        }
      }, diagram);
      if (result.error) {
        throw new Error(`Mermaid failed in ${diagram.occurrences.map((item) => `${item.path} (diagram ${item.number})`).join(', ')}:\n${result.error}`);
      }
      await writeFile(path.join(imageDirectory, diagram.id + '.svg'), result.svg);
      await page.locator('#diagram').screenshot({ path: path.join(imageDirectory, diagram.id + '.png'), timeout: 60000 });
      rendered++;
      console.log(`Rendered diagram ${rendered}/${pending.length}: ${diagram.occurrences[0].path}`);
    }
  } finally {
    if (browser) await browser.close();
    await new Promise((resolve) => server.close(resolve));
  }
}

// Embedded assets let sandboxed previews load safely even when opened via file://.
for (const [id, html] of previews) {
  const $ = load(html);
  for (const element of $('img[src]').toArray()) {
    const node = $(element);
    const src = node.attr('src');
    let file;
    if (src.startsWith('../diagrams/')) file = await safeFile(imageDirectory, src.slice('../diagrams/'.length));
    else if (src.startsWith('../../../source/')) file = await safeFile(sourceRoot, decodeURIComponent(src.slice('../../../source/'.length)));
    else continue;
    if (!file) throw new Error(`Missing image in generated document ${id}: ${src}`);
    const mime = mimeTypes[path.extname(file)] || 'application/octet-stream';
    node.attr('src', `data:${mime};base64,${(await readFile(file)).toString('base64')}`);
  }
  await writeFile(path.join(documentDirectory, id + '.html'), $.html());
}

const finalFiles = await listFiles(sourceRoot);
if (JSON.stringify(finalFiles) !== JSON.stringify(files)) {
  throw new Error('Source files were added or removed during the build. Rebuild against a stable source folder.');
}
for (const [relative, originalHash] of Object.entries(sourceHashes)) {
  if (hash(await readFile(path.join(sourceRoot, relative))) !== originalHash) {
    throw new Error(`Source changed during build: ${relative}. Rebuild against a stable source folder.`);
  }
}
const manifest = {
  builtAt: new Date().toISOString(), source: config.source,
  sourceHref: encodePath(config.source.replace(/\\/g, '/')).replace(/\/?$/, '/'),
  title: config.title, workspace: config.workspace,
  documents: [...documents.values()].map(({ source, ...document }) => document),
  diagrams: [...diagrams.values()].map(({ source, ...diagram }) => diagram),
  sourceHashes
};
await writeFile(path.join(generatedRoot, 'manifest.js'), 'window.ASSESSMENTS = ' + JSON.stringify(manifest) + ';\n');
await writeFile(path.join(generatedRoot, 'build-info.json'), JSON.stringify({
  builtAt: manifest.builtAt, documents: documents.size, diagrams: diagrams.size,
  diagramOccurrences: [...documents.values()].reduce((total, doc) => total + doc.diagrams.length, 0),
  mermaidVersion, sourceHashes
}, null, 2) + '\n');
let removed = 0;
const outputs = [
  [documentDirectory, new Set([...documents.values()].flatMap(({ id }) => [id + '.html', id + '.source.html'])), /^[a-f0-9]{20}(?:\.source)?\.html$/],
  [imageDirectory, new Set([...diagrams.keys()].flatMap((id) => [id + '.png', id + '.svg'])), /^[a-f0-9]{64}\.(?:png|svg)$/]
];
for (const [directory, expected, pattern] of outputs) {
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    if (entry.isFile() && pattern.test(entry.name) && !expected.has(entry.name)) {
      await unlink(path.join(directory, entry.name));
      removed++;
    }
  }
}
if (removed) console.log(`Removed ${removed} obsolete generated previews and image files.`);
console.log(`Built ${documents.size} documents and ${diagrams.size} unique diagram images (${rendered} new). Source files unchanged.`);
