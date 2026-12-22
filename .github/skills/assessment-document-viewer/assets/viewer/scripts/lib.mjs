import { createHash } from 'node:crypto';
import { readdir, realpath, stat, readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { existsSync } from 'node:fs';
import MarkdownIt from 'markdown-it';
import { load } from 'cheerio';
import { parse } from 'csv-parse/sync';
import { chromium } from 'playwright';

export const root = fileURLToPath(new URL('../', import.meta.url));
export const config = JSON.parse(await readFile(path.join(root, 'viewer.config.json'), 'utf8'));
for (const key of ['source', 'title', 'workspace']) {
  if (typeof config[key] !== 'string' || !config[key].trim()) throw new Error(`viewer.config.json requires a non-empty ${key} string.`);
}
export const sourceRoot = await realpath(path.resolve(root, config.source));
const canonicalRoot = await realpath(root);
const contains = (parent, child) => parent === child || child.startsWith(parent.endsWith(path.sep) ? parent : parent + path.sep);
if (contains(sourceRoot, canonicalRoot) || contains(canonicalRoot, sourceRoot)) {
  throw new Error('Viewer and source must be separate, non-overlapping directory trees.');
}
export const generatedRoot = path.join(root, 'generated');
export const escape = (value) => String(value).replace(/[&<>"']/g, (c) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
})[c]);
export const hash = (value) => createHash('sha256').update(value).digest('hex');
export const encodePath = (value) => value.split('/').map(encodeURIComponent).join('/');

export function prepareMermaid(source) {
  if (!/^\s*sequenceDiagram\b/.test(source)) return source;
  return source.split('\n').map((line) => {
    if (line.trimStart().startsWith('%%')) return line;
    const colon = line.indexOf(':');
    if (colon < 0) return line;
    return line.slice(0, colon + 1) + line.slice(colon + 1).replace(
      /(#(?:\d+|[a-z]+);|&(?:#\d+|[a-z]+);)|;/gi,
      (match, entity) => entity || '#59;'
    );
  }).join('\n');
}

export async function listFiles(directory, prefix = '') {
  const entries = await readdir(directory, { withFileTypes: true });
  const result = [];
  for (const entry of entries.sort((a, b) => a.name.localeCompare(b.name))) {
    if (entry.name.startsWith('.')) continue;
    const relative = prefix + entry.name;
    if (entry.isDirectory()) result.push(...await listFiles(path.join(directory, entry.name), relative + '/'));
    else if (entry.isFile()) result.push(relative);
    else throw new Error(`Unsupported symbolic link or special file: ${relative}`);
  }
  return result;
}

export function resolveReference(from, href) {
  if (!href || href.startsWith('#') || /^(?:[a-z][a-z\d+.-]*:|\/\/)/i.test(href)) return null;
  const match = href.match(/^([^?#]*)(?:\?[^#]*)?(?:#(.*))?$/);
  if (!match) return null;
  let decoded;
  let anchor;
  try {
    decoded = decodeURIComponent(match[1]);
    anchor = decodeURIComponent(match[2] || '');
  } catch {
    return null;
  }
  const resolved = path.posix.normalize(path.posix.join(path.posix.dirname(from), decoded));
  if (resolved === '..' || resolved.startsWith('../') || decoded.startsWith('/')) {
    return { outside: true, path: resolved, anchor };
  }
  return { path: resolved, anchor };
}

export async function safeFile(directory, relative) {
  const base = await realpath(directory);
  const candidate = path.resolve(base, relative);
  if (candidate !== base && !candidate.startsWith(base + path.sep)) return null;
  try {
    const resolved = await realpath(candidate);
    if (!resolved.startsWith(base + path.sep)) return null;
    return (await stat(resolved)).isFile() ? resolved : null;
  } catch (error) {
    if (error.code === 'ENOENT' || error.code === 'ENOTDIR') return null;
    throw error;
  }
}

export async function launchBrowser() {
  const candidates = [
    process.env.CHROME_PATH,
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge'
  ].filter(Boolean);
  const executablePath = candidates.find((candidate) => existsSync(candidate));
  return chromium.launch({ executablePath, headless: true });
}

export function createMarkdown(registerDiagram) {
  const markdown = new MarkdownIt({ html: true, linkify: true, typographer: false });
  const originalFence = markdown.renderer.rules.fence;
  markdown.renderer.rules.fence = (tokens, index, options, env, self) => {
    if (tokens[index].info.trim().toLowerCase() === 'mermaid') {
      return `<div data-viewer-diagram="${registerDiagram(tokens[index].content)}"></div>`;
    }
    return originalFence(tokens, index, options, env, self);
  };
  return markdown;
}

export function renderCsv(source) {
  const rows = parse(source, { bom: true, relax_column_count: true, skip_empty_lines: true });
  if (!rows.length) return '<p>This CSV file is empty.</p>';
  return '<div class="table-scroll"><table><thead><tr>' +
    rows[0].map((cell) => `<th scope="col">${escape(cell)}</th>`).join('') +
    '</tr></thead><tbody>' + rows.slice(1).map((row) =>
    '<tr>' + row.map((cell) => `<td>${escape(cell)}</td>`).join('') + '</tr>'
  ).join('') + '</tbody></table></div>';
}

export function addHeadingIds($) {
  const used = new Set($('[id]').toArray().map((node) => $(node).attr('id')));
  const headings = [];
  $('h1,h2,h3').each((index, element) => {
    const heading = $(element);
    const text = heading.text().trim();
    if (!text) return;
    let id = heading.attr('id');
    if (!id) {
      const base = text.toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, '').trim().replace(/\s+/g, '-') || 'section';
      id = base;
      let suffix = 1;
      while (used.has(id)) id = `${base}-${suffix++}`;
      heading.attr('id', id);
      used.add(id);
    }
    headings.push({ id, text, level: Number(element.tagName.slice(1)) });
  });
  return headings;
}

export function rewriteLinks($, documentPath, documents) {
  $('a[href]').each((index, element) => {
    const node = $(element);
    const href = node.attr('href');
    const reference = resolveReference(documentPath, href);
    if (!reference) {
      if (/^https?:/i.test(href)) node.attr({ target: '_blank', rel: 'noopener noreferrer' });
      return;
    }
    const target = documents.get(reference.path);
    if (target) {
      node.attr({
        href: `${target.id}.html${reference.anchor ? '#' + encodeURIComponent(reference.anchor) : ''}`,
        'data-viewer-path': reference.path,
        'data-viewer-anchor': reference.anchor
      });
    } else {
      node.attr({ 'data-viewer-unavailable': href, href: '#' });
    }
  });
  $('img[src],link[href],source[src],video[src],audio[src]').each((index, element) => {
    const node = $(element);
    if (node.attr('data-viewer-asset') !== undefined) return;
    const attr = element.tagName === 'link' ? 'href' : 'src';
    const value = node.attr(attr);
    if (value.startsWith('../diagrams/')) return;
    const reference = resolveReference(documentPath, value);
    if (reference && !reference.outside) node.attr(attr, '../../../source/' + encodePath(reference.path));
  });
}

export function extractText(html) {
  const $ = load(html);
  $('script,style').remove();
  return $.text().replace(/\s+/g, ' ').trim();
}

export const mimeTypes = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8',
  '.md': 'text/plain; charset=utf-8', '.yaml': 'text/plain; charset=utf-8',
  '.yml': 'text/plain; charset=utf-8', '.csv': 'text/csv; charset=utf-8',
  '.py': 'text/plain; charset=utf-8', '.txt': 'text/plain; charset=utf-8',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg', '.gif': 'image/gif', '.webp': 'image/webp',
  '.pdf': 'application/pdf', '.woff2': 'font/woff2', '.ico': 'image/x-icon'
};
