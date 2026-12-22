import { readFile, writeFile, rename, unlink } from 'node:fs/promises';
import path from 'node:path';
import { gzipSync } from 'node:zlib';
import { load } from 'cheerio';
import { root, sourceRoot, generatedRoot, listFiles, hash, mimeTypes } from './lib.mjs';

const manifest = JSON.parse((await readFile(path.join(generatedRoot, 'manifest.js'), 'utf8'))
  .replace(/^window\.ASSESSMENTS = /, '').replace(/;\s*$/, ''));
delete manifest.sourceHref;
manifest.source = path.basename(sourceRoot);
const files = await listFiles(sourceRoot);
if (JSON.stringify(files) !== JSON.stringify(manifest.documents.map((doc) => doc.path))) {
  throw new Error('The assessment file list changed. Rebuild against a stable source folder.');
}
const assets = {};
for (const doc of manifest.documents) {
  const original = await readFile(path.join(sourceRoot, doc.path));
  if (hash(original) !== manifest.sourceHashes[doc.path]) {
    throw new Error(`Assessment changed since the viewer build: ${doc.path}. Rebuild before exporting.`);
  }
  assets[`originals/${doc.id}`] = {
    type: mimeTypes[path.extname(doc.path).toLowerCase()] || 'application/octet-stream',
    data: original.toString('base64')
  };
  for (const suffix of ['', '.source']) {
    const key = `generated/documents/${doc.id}${suffix}.html`;
    const $ = load(await readFile(path.join(root, key), 'utf8'));
    // Store each diagram once; embed its data URI only when a preview is opened.
    $('[data-viewer-image]').each((index, element) => {
      const id = $(element).attr('data-viewer-image');
      $(element).find('img').removeAttr('src').attr('data-viewer-inline-src', `generated/diagrams/${id}.png`);
    });
    $('a[data-viewer-path]').attr('href', '#');
    $('script').each((index, element) => {
      const script = $(element).html() || '';
      // Some report tooltips receive document-level mouse events, not Elements.
      $(element).text(script.replace(
        'const getGridTooltipTarget = (node) => {',
        'const getGridTooltipTarget = (node) => { if (!(node instanceof Element)) return null;'
      ));
    });
    assets[key] = { type: 'text/html; charset=utf-8', text: suffix ? $.html().replace(/\r/g, '&#13;') : $.html() };
  }
}
for (const diagram of manifest.diagrams) {
  for (const extension of ['png', 'svg']) {
    const key = `generated/diagrams/${diagram.id}.${extension}`;
    assets[key] = {
      type: mimeTypes['.' + extension],
      data: (await readFile(path.join(root, key))).toString('base64')
    };
  }
}
for (const [file, expected] of Object.entries(manifest.sourceHashes)) {
  if (hash(await readFile(path.join(sourceRoot, file))) !== expected) {
    throw new Error(`Source changed during export: ${file}. Rebuild against a stable source folder.`);
  }
}
if (JSON.stringify(await listFiles(sourceRoot)) !== JSON.stringify(files)) {
  throw new Error('Source files were added or removed during export. Rebuild against a stable source folder.');
}

const payload = gzipSync(JSON.stringify({ manifest, assets }), { level: 9 }).toString('base64');
const $ = load(await readFile(path.join(root, 'index.html'), 'utf8'));
$('script[src]').remove();
$('link[rel="stylesheet"]').replaceWith($('<style></style>').text(await readFile(path.join(root, 'styles.css'), 'utf8')));
$('head').append('<meta name="assessment-viewer-format" content="standalone-v1">');
$('head').prepend('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; img-src data: blob:; frame-src blob:; connect-src \'none\'; object-src \'none\'; base-uri \'none\'; form-action \'none\'">');
$('#library-view').html('<div class="empty-state"><h2>Opening the portable library...</h2><p>Unpacking the embedded documents and diagrams locally.</p></div>');
$('body').append($('<script type="application/octet-stream" id="assessment-data"></script>').text(payload));
const application = await readFile(path.join(root, 'app.js'), 'utf8');
const bootstrap = `(async () => {
  try {
    if (!window.DecompressionStream) throw new Error('This portable library requires a current Chrome, Edge, Firefox or Safari browser.');
    const packed = document.getElementById('assessment-data');
    const bytes = Uint8Array.from(atob(packed.textContent.trim()), (char) => char.charCodeAt(0));
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
    const bundle = JSON.parse(await new Response(stream).text());
    window.ASSESSMENTS = bundle.manifest;
    window.ASSESSMENT_ASSETS = bundle.assets;
    packed.remove();
    ${application}
  } catch (error) {
    console.error('Unable to open the portable assessment library:', error);
    const message = document.createElement('p');
    message.className = 'fatal-error';
    message.setAttribute('role', 'alert');
    message.textContent = 'Unable to open this library: ' + error.message;
    document.getElementById('library-view').replaceChildren(message);
  }
})();`;
$('body').append($('<script></script>').text(bootstrap));
const output = path.join(root, 'assessments-standalone.html');
const temporary = path.join(root, '.assessments-standalone.tmp.html');
try {
  await writeFile(temporary, $.html(), { flag: 'wx' });
  await rename(temporary, output);
} catch (error) {
  if (error.code !== 'EEXIST') await unlink(temporary).catch((cleanupError) => {
    if (cleanupError.code !== 'ENOENT') console.error('Unable to remove temporary export:', cleanupError);
  });
  throw error;
}
console.log(`Created ${output}\n${manifest.documents.length} documents, ${manifest.diagrams.length} diagram images, ${(Buffer.byteLength($.html()) / 1048576).toFixed(1)} MB. No supporting files required.`);
