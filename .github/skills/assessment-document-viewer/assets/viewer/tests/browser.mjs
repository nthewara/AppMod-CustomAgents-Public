import assert from 'node:assert/strict';
import { copyFile, mkdtemp, readdir, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { gunzipSync } from 'node:zlib';
import { load } from 'cheerio';
import { root, sourceRoot, generatedRoot, launchBrowser, hash, listFiles } from '../scripts/lib.mjs';

const exported = path.join(root, 'assessments-standalone.html');
const $ = load(await readFile(exported, 'utf8'));
assert.equal($('meta[name="assessment-viewer-format"]').attr('content'), 'standalone-v1');
assert.equal($('script[src],link[rel="stylesheet"]').length, 0, 'HTML must not depend on external scripts/styles');
const { manifest, assets } = JSON.parse(gunzipSync(Buffer.from($('#assessment-data').text(), 'base64')).toString('utf8'));
assert.deepEqual(manifest.documents.map((doc) => doc.path), await listFiles(sourceRoot));
for (const doc of manifest.documents) {
  const original = Buffer.from(assets[`originals/${doc.id}`].data, 'base64');
  assert.equal(hash(original), manifest.sourceHashes[doc.path], `Embedded original mismatch: ${doc.path}`);
  assert.equal(hash(original), hash(await readFile(path.join(sourceRoot, doc.path))));
  for (const suffix of ['', '.source']) {
    assert.ok(assets[`generated/documents/${doc.id}${suffix}.html`]?.text, `Missing preview: ${doc.path}`);
  }
}
for (const diagram of manifest.diagrams) {
  for (const extension of ['png', 'svg']) {
    const key = `generated/diagrams/${diagram.id}.${extension}`;
    assert.equal(hash(Buffer.from(assets[key].data, 'base64')), hash(await readFile(path.join(root, key))));
  }
}
console.log(`Embedded data verified: ${manifest.documents.length} exact originals and ${manifest.diagrams.length} PNG/SVG pairs.`);

const temporary = await mkdtemp(path.join(tmpdir(), 'assessment-single-file-'));
const isolated = path.join(temporary, 'Portable assessment library.html');
await copyFile(exported, isolated);
assert.deepEqual(await readdir(temporary), ['Portable assessment library.html']);
let browser;
try {
  browser = await launchBrowser();
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
  const page = await context.newPage();
  const errors = [];
  const unexpectedRequests = [];
  const observe = (target) => {
    target.on('pageerror', (error) => errors.push(error.message));
    target.on('request', (request) => {
      const url = request.url();
      if (!url.startsWith('blob:') && !url.startsWith('data:') &&
          url.split('#')[0] !== pathToFileURL(isolated).href) unexpectedRequests.push(url);
    });
  };
  observe(page);
  await context.route(/^https?:/, (route) => route.abort());
  await page.goto(pathToFileURL(isolated).href);
  await page.waitForFunction(() => window.ASSESSMENTS && document.querySelectorAll('.stat-value').length === 4);
  assert.equal(await page.locator('.stat-value').first().textContent(), String(manifest.documents.length));
  assert.equal(await page.locator('.collection').count(), new Set(manifest.documents.map((doc) => doc.category)).size);
  assert.equal(await page.locator('#library-title').textContent(), manifest.title);
  assert.equal(await page.locator('#source-label').textContent(), 'SELF-CONTAINED HTML');

  async function openDocument(doc, mode = '') {
    const key = doc.id + (mode === 'source' ? '.source' : '');
    const currentFrame = page.frames().find((frame) => frame.url().startsWith('blob:'));
    if (await page.locator('#document-frame').getAttribute('data-document') === key && currentFrame) return currentFrame;
    const navigated = page.waitForEvent('framenavigated', {
      predicate: (frame) => frame.parentFrame() === page.mainFrame() && frame.url().startsWith('blob:')
    });
    await page.evaluate(({ docPath, display }) => {
      location.hash = new URLSearchParams({ doc: docPath, ...(display ? { mode: display } : {}) }).toString();
    }, { docPath: doc.path, display: mode });
    const frame = await navigated;
    await frame.waitForLoadState('load');
    return frame;
  }

  async function downloadOriginal(doc) {
    await openDocument(doc);
    const completed = page.waitForEvent('download');
    await page.locator('#download-original').click();
    const download = await completed;
    assert.equal(download.suggestedFilename(), doc.name);
    assert.equal(hash(await readFile(await download.path())), manifest.sourceHashes[doc.path], `Changed download: ${doc.path}`);
  }

  let decodedImages = 0;
  let checkedTabs = 0;
  for (const doc of manifest.documents) {
    const frame = await openDocument(doc);
    assert.ok(await frame.locator('body').count(), `Missing preview: ${doc.path}`);
    const dimensions = await frame.evaluate(async () => {
      const images = [];
      for (const image of document.images) {
        image.loading = 'eager';
        await image.decode();
        images.push(image.naturalWidth);
      }
      return images;
    });
    assert.ok(dimensions.every((width) => width > 0), `Broken embedded image: ${doc.path}`);
    decodedImages += dimensions.length;
    if (load(assets[`generated/documents/${doc.id}.source.html`].text)('pre.source-code > code').length) {
      const sourceFrame = await openDocument(doc, 'source');
      assert.equal(await sourceFrame.locator('pre.source-code > code').textContent(),
        await readFile(path.join(sourceRoot, doc.path), 'utf8'), `Source view changed text or line endings: ${doc.path}`);
    }
    if (!['html', 'htm'].includes(doc.extension)) continue;
    await openDocument(doc);
    const tabs = frame.locator('.tab-btn[data-tab], [role="tab"][aria-controls], .report-tab[data-target]');
    for (let index = 0; index < await tabs.count(); index++) {
      const tab = tabs.nth(index);
      if (!await tab.isVisible() || !await tab.isEnabled()) continue;
      const target = await tab.evaluate((node) => node.getAttribute('aria-controls') || node.dataset.tab || node.dataset.target);
      await tab.click();
      assert.ok(await frame.locator('[id]').evaluateAll((nodes, id) =>
        nodes.some((node) => node.id === id && node.checkVisibility()), target), `HTML tab failed: ${doc.path} #${target}`);
      checkedTabs++;
    }
  }
  console.log(`Isolated HTML rendered ${manifest.documents.length} documents, decoded ${decodedImages} images and checked ${checkedTabs} HTML tabs.`);

  await page.evaluate(() => { location.hash = 'view=documents'; });
  await page.waitForFunction((count) => document.querySelectorAll('.doc-table tbody tr').length === count, manifest.documents.length);
  if (manifest.documents.length) {
    const doc = manifest.documents[0];
    const query = doc.name;
    await page.locator('#search').fill(query);
    await page.waitForFunction((value) => new URLSearchParams(location.hash.slice(1)).get('q') === value, query);
    const terms = query.toLowerCase().split(/\s+/).filter(Boolean);
    const matches = manifest.documents.filter((item) => terms.every((term) =>
      `${item.path} ${item.title} ${item.searchText}`.toLowerCase().includes(term)));
    await page.waitForFunction((count) => document.querySelectorAll('.doc-table tbody tr').length === count, matches.length);
    await page.locator('#search').fill('');
    await page.waitForFunction(() => !new URLSearchParams(location.hash.slice(1)).has('q'));
    const types = { md: 'Markdown', markdown: 'Markdown', html: 'HTML', htm: 'HTML', yaml: 'YAML', yml: 'YAML', json: 'JSON', csv: 'CSV' };
    const typeName = (item) => types[item.extension] || item.extension.toUpperCase() || 'File';
    await page.locator('#type-filter').selectOption({ label: typeName(doc) });
    await page.waitForFunction((count) => document.querySelectorAll('.doc-table tbody tr').length === count,
      manifest.documents.filter((item) => typeName(item) === typeName(doc)).length);
    await page.locator('#category-filter').selectOption({ label: doc.category });
    await page.waitForFunction((category) => new URLSearchParams(location.hash.slice(1)).get('category') === category, doc.category);
  }
  await page.locator('#search').fill('no-result-5721c4');
  await page.waitForFunction(() => location.hash.includes('q=no-result-5721c4'));
  assert.match(await page.locator('.empty-state').textContent(), /No documents/);

  const diagramDocument = manifest.documents.find((doc) => doc.extension === 'md' && doc.diagrams.length) ||
    manifest.documents.find((doc) => doc.diagrams.length);
  if (diagramDocument) {
    const frame = await openDocument(diagramDocument);
    const diagram = diagramDocument.diagrams[0];
    await page.locator(`#outline [data-anchor="${diagram.anchor}"]`).click();
    await frame.waitForFunction((id) => document.getElementById(id).checkVisibility(), diagram.anchor);
    await frame.locator('[data-viewer-image]').first().click();
    await page.locator('#image-dialog').waitFor({ state: 'visible' });
    await page.locator('#dialog-image').evaluate((image) => image.decode());
    await page.locator('#zoom-in').click();
    assert.equal(await page.locator('#zoom-label').textContent(), '125%');
    for (const extension of ['png', 'svg']) {
      const completed = page.waitForEvent('download');
      await page.locator('#download-' + extension).click();
      const download = await completed;
      assert.equal(download.suggestedFilename(), diagram.id + '.' + extension);
      assert.equal(hash(await readFile(await download.path())), hash(await readFile(path.join(generatedRoot, 'diagrams', download.suggestedFilename()))));
    }
    await page.keyboard.press('Escape');
    const inlineDownload = page.waitForEvent('download');
    await frame.locator('[data-viewer-download][data-format="png"]').first().click();
    assert.equal((await inlineDownload).suggestedFilename(), diagram.id + '.png');
  }
  const formats = new Set();
  for (const doc of manifest.documents) {
    if (formats.has(doc.extension)) continue;
    formats.add(doc.extension);
    await downloadOriginal(doc);
  }
  const linked = manifest.documents.find((doc) =>
    load(assets[`generated/documents/${doc.id}.html`].text)('a[data-viewer-path]').toArray()
      .some((node) => node.attribs['data-viewer-path'] !== doc.path));
  if (linked) {
    const frame = await openDocument(linked);
    const targetPath = await frame.locator('a[data-viewer-path]').evaluateAll((nodes, from) =>
      nodes.find((node) => node.dataset.viewerPath !== from).dataset.viewerPath, linked.path);
    await frame.locator('a[data-viewer-path]').evaluateAll((nodes, target) =>
      nodes.find((node) => node.dataset.viewerPath === target).click(), targetPath);
    await page.waitForFunction((target) => new URLSearchParams(location.hash.slice(1)).get('doc') === target, targetPath);
    await page.waitForFunction((id) => document.getElementById('document-frame').dataset.document === id,
      manifest.documents.find((doc) => doc.path === targetPath).id);
    await page.evaluate(() => history.back());
    await page.waitForFunction((target) => new URLSearchParams(location.hash.slice(1)).get('doc') === target, linked.path);
  }
  if (manifest.documents.length) {
    const doc = manifest.documents[0];
    await openDocument(doc);
    const popupOpened = page.waitForEvent('popup');
    await page.locator('#open-original').click();
    const popup = await popupOpened;
    observe(popup);
    await popup.waitForFunction((id) => document.getElementById('document-frame')?.dataset.document === id, doc.id);
    await popup.close();
  }
  await page.evaluate(() => { location.hash = 'view=diagrams'; });
  await page.waitForFunction((count) => document.querySelectorAll('.diagram-card').length === count, manifest.diagrams.length);
  await page.locator('.diagram-card img').evaluateAll(async (images) => {
    for (const image of images) { image.loading = 'eager'; await image.decode(); }
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.evaluate(() => { location.hash = ''; });
  await page.locator('.hero').waitFor();
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, 'Mobile overflow');
  await page.locator('#menu').click();
  await page.locator('[data-nav="documents"]').click();
  await page.waitForFunction(() => document.getElementById('menu').getAttribute('aria-expanded') === 'false');
  assert.deepEqual(errors, [], 'Portable viewer JavaScript errors');
  assert.deepEqual(unexpectedRequests, [], 'HTML accessed a supporting file or network resource');
  console.log(`Isolated single-file checks passed, including ${formats.size} original download formats, offline images, navigation, history, new tabs and mobile layout.`);
} finally {
  if (browser) await browser.close();
  await rm(temporary, { recursive: true });
}
