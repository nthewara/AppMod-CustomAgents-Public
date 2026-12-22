(() => {
  const $ = (selector) => document.querySelector(selector);
  const html = (value) => String(value).replace(/[&<>"']/g, (char) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[char]);
  const data = window.ASSESSMENTS;
  const embedded = window.ASSESSMENT_ASSETS;
  if (!data || !embedded) throw new Error('The embedded library is missing. Rebuild the standalone HTML from the source folder.');
  const assetUrls = new Map();
  const assetURL = (path) => {
    if (assetUrls.has(path)) return assetUrls.get(path);
    const asset = embedded[path];
    if (!asset) throw new Error(`Missing embedded viewer asset: ${path}`);
    const content = asset.text === undefined ? Uint8Array.from(atob(asset.data), (char) => char.charCodeAt(0)) :
      asset.text.replace(/data-viewer-inline-src="([^"]+)"/g, (match, imagePath) => {
        const image = embedded[imagePath];
        if (!image?.data || !image.type.startsWith('image/')) throw new Error(`Missing embedded image: ${imagePath}`);
        return `src="data:${image.type};base64,${image.data}"`;
      });
    const url = URL.createObjectURL(new Blob([content], { type: asset.type }));
    assetUrls.set(path, url);
    return url;
  };
  const diagramURL = (id, format = 'png') => assetURL(`generated/diagrams/${id}.${format}`);
  const documents = new Map(data.documents.map((doc) => [doc.path, doc]));
  const diagrams = new Map(data.diagrams.map((diagram) => [diagram.id, diagram]));
  const categories = [...new Set(data.documents.map((doc) => doc.category))].sort();
  const frame = $('#document-frame');
  const reader = $('#reader-view');
  const library = $('#library-view');
  let currentDocument = null;
  let currentAnchor = '';
  let sourceMode = false;
  let tocVisible = true;
  let searchTimer;
  let noticeTimer;
  let zoom = 100;
  const fileSize = (size) => size < 1024 ? `${size} B` : size < 1048576 ? `${(size / 1024).toFixed(1)} KB` : `${(size / 1048576).toFixed(1)} MB`;
  const route = () => new URLSearchParams(location.hash.slice(1));
  const href = (params) => '#' + new URLSearchParams(params).toString();
  const documentHref = (path, anchor = '') => href({ doc: path, ...(anchor ? { section: anchor } : {}) });
  const notify = (message) => {
    const notice = $('#notification');
    clearTimeout(noticeTimer);
    notice.textContent = message;
    notice.hidden = false;
    noticeTimer = setTimeout(() => { notice.hidden = true; }, 7000);
  };
  const navigate = (params, replace = false) => {
    const next = href(params);
    if (location.hash === next || (replace && location.hash)) {
      history.replaceState(null, '', next);
      render();
    } else location.hash = next;
  };
  const typeName = (doc) => ({ md: 'Markdown', markdown: 'Markdown', html: 'HTML', htm: 'HTML', yaml: 'YAML', yml: 'YAML', json: 'JSON', csv: 'CSV' })[doc.extension] || doc.extension.toUpperCase() || 'File';
  const badge = (doc) => `<span class="type-badge ${html(doc.extension)}">${html(typeName(doc))}</span>`;
  const matches = (doc, params) => {
    const terms = (params.get('q') || '').toLowerCase().trim().split(/\s+/).filter(Boolean);
    return (!params.get('category') || doc.category === params.get('category')) &&
      (!params.get('type') || typeName(doc) === params.get('type')) &&
      terms.every((term) => `${doc.path} ${doc.title} ${doc.searchText}`.toLowerCase().includes(term));
  };
  const docRows = (docs) => `<table class="doc-table"><thead><tr><th scope="col">DOCUMENT / SOURCE PATH</th><th scope="col">FORMAT</th><th scope="col">SIZE</th></tr></thead><tbody>${docs.map((doc) =>
    `<tr><td><a class="doc-title" href="${html(documentHref(doc.path))}">${html(doc.title)}</a><span class="doc-subtitle" title="${html(doc.path)}">${html(doc.path)}${doc.diagrams.length ? ` · ${doc.diagrams.length} diagram${doc.diagrams.length === 1 ? '' : 's'}` : ''}</span></td><td>${badge(doc)}</td><td>${fileSize(doc.size)}</td></tr>`
  ).join('')}</tbody></table>`;

  function treeMarkup(docs) {
    const tree = { folders: new Map(), files: [] };
    for (const doc of docs) {
      const parts = doc.path.split('/');
      let node = tree;
      for (const part of parts.slice(0, -1)) {
        if (!node.folders.has(part)) node.folders.set(part, { folders: new Map(), files: [], count: 0 });
        node = node.folders.get(part);
        node.count++;
      }
      node.files.push(doc);
    }
    const branch = (node, prefix = '', depth = 0) => {
      const folders = [...node.folders].sort(([a], [b]) => a.localeCompare(b)).map(([name, child]) => {
        const path = prefix + name + '/';
        return `<details data-folder="${html(path)}" ${depth === 0 ? 'open' : ''}><summary title="${html(name)}"><span class="folder-name">${html(name)}</span><small>${child.count}</small></summary>${branch(child, path, depth + 1)}</details>`;
      }).join('');
      const files = node.files.map((doc) =>
        `<button class="file-button" type="button" data-path="${html(doc.path)}" title="${html(doc.path)}"><span class="file-icon">${html(doc.extension.toUpperCase())}</span><span class="file-name">${html(doc.name)}</span></button>`
      ).join('');
      return folders + files;
    };
    return branch(tree);
  }

  function renderTree(query) {
    const tree = $('#file-tree');
    const previous = [...tree.querySelectorAll('details[open]')].map((node) => node.dataset.folder);
    const subset = query ? data.documents.filter((doc) => matches(doc, new URLSearchParams({ q: query }))) : data.documents;
    tree.innerHTML = subset.length ? treeMarkup(subset) : '<p class="folder-empty">No matching documents.</p>';
    tree.querySelectorAll('details').forEach((detail) => {
      if (previous.includes(detail.dataset.folder) || query) detail.open = true;
    });
    if (currentDocument) {
      const selected = [...tree.querySelectorAll('[data-path]')].find((button) => button.dataset.path === currentDocument.path);
      if (selected) {
        selected.classList.add('selected');
        selected.setAttribute('aria-current', 'page');
        let parent = selected.parentElement;
        while (parent && parent !== tree) {
          if (parent.tagName === 'DETAILS') parent.open = true;
          parent = parent.parentElement;
        }
      }
    }
  }

  function filters(params, count, diagramView = false) {
    const types = [...new Set(data.documents.map(typeName))].sort();
    return `<div class="section-bar"><label class="sr-only" for="category-filter">Filter by collection</label><select id="category-filter"><option value="">All collections</option>${categories.map((category) => `<option ${params.get('category') === category ? 'selected' : ''}>${html(category)}</option>`).join('')}</select>${diagramView ? '' : `<label class="sr-only" for="type-filter">Filter by format</label><select id="type-filter"><option value="">All formats</option>${types.map((type) => `<option ${params.get('type') === type ? 'selected' : ''}>${html(type)}</option>`).join('')}</select>`}<span class="result-count">${count} ${diagramView ? 'diagram images' : 'documents'}${params.get('q') ? ` matching “${html(params.get('q'))}”` : ''}</span></div>`;
  }

  function home() {
    const reports = data.documents.filter((doc) => doc.extension === 'html' && /report\.html$/i.test(doc.name)).slice(0, 8);
    const occurrences = data.documents.reduce((sum, doc) => sum + doc.diagrams.length, 0);
    library.innerHTML = `<section class="hero"><div class="eyebrow">THE MODERNISATION EVIDENCE ROOM</div><h1>Every assessment.<br><em>One clear view.</em></h1><p>Explore the evidence, follow the architecture, and find the detail. Your assessment documents, connected in one read-only library.</p><div class="hero-bottom"><a class="hero-link" href="#view=documents">EXPLORE THE DOCUMENTS <span aria-hidden="true">&#8594;</span></a><span class="hero-note">SOURCE-PRESERVING / LOCALLY RENDERED</span></div></section>
      <section class="stats" aria-label="Library statistics"><div class="stat"><span class="stat-value">${data.documents.length}</span><span class="stat-label">Documents</span></div><div class="stat"><span class="stat-value">${categories.length}</span><span class="stat-label">Collections</span></div><div class="stat"><span class="stat-value">${data.diagrams.length}</span><span class="stat-label">Diagram images</span></div><div class="stat"><span class="stat-value">${occurrences}</span><span class="stat-label">Diagram references</span></div></section>
      <section><div class="section-heading"><div><h2>Browse the collections</h2><p>Organised exactly as your source folder.</p></div><span class="eyebrow">${String(categories.length).padStart(2, '0')} COLLECTIONS</span></div><div class="collections">${categories.map((category, index) => {
        const docs = data.documents.filter((doc) => doc.category === category);
        const images = docs.reduce((sum, doc) => sum + doc.diagrams.length, 0);
        return `<a class="collection" href="${html(href({ view: 'documents', category }))}"><span class="collection-number">${String(index + 1).padStart(2, '0')} / COLLECTION</span><span class="collection-arrow" aria-hidden="true">&#8599;</span><h3>${html(category)}</h3><p>${docs.length} documents${images ? ` &nbsp; / &nbsp; ${images} diagrams` : ''}</p><div class="collection-rule"></div></a>`;
      }).join('')}</div></section><section><div class="section-heading"><h2>Assessment reports</h2><a href="#view=documents&type=HTML">VIEW ALL HTML REPORTS &#8599;</a></div>${docRows(reports)}</section>`;
  }

  function documentList(params) {
    const docs = data.documents.filter((doc) => matches(doc, params));
    const title = params.get('q') ? 'Search the evidence.' : params.get('category') || 'The complete library.';
    library.innerHTML = `<header class="page-heading"><div class="eyebrow">ASSESSMENTS / DOCUMENT INDEX</div><h1>${html(title)}</h1><p>Reports, source inventories, registries and supporting files. Nothing edited, nothing left out.</p></header>${filters(params, docs.length)}${docs.length ? docRows(docs) : '<div class="empty-state"><h2>No documents found.</h2><p>Try a different search, collection or format.</p></div>'}`;
  }

  function diagramList(params) {
    const shown = data.diagrams.map((diagram) => ({ ...diagram, matching: diagram.occurrences.filter((item) => matches(documents.get(item.path), params)) })).filter((diagram) => diagram.matching.length);
    library.innerHTML = `<header class="page-heading"><div class="eyebrow">ASSESSMENTS / VISUAL INDEX</div><h1>The diagram atlas.</h1><p>Mermaid, rendered into real images. Inspect, zoom and download locally. Identical diagrams share one image.</p></header>${filters(params, shown.length, true)}<div class="diagram-grid">${shown.map((diagram) => {
      const occurrence = diagram.matching[0];
      return `<button type="button" class="diagram-card" data-diagram="${diagram.id}" data-occurrence-path="${html(occurrence.path)}" data-occurrence-anchor="${html(occurrence.anchor)}"><span class="thumbnail"><img src="${diagramURL(diagram.id)}" alt="${html(occurrence.title)}" loading="lazy"></span><span class="diagram-info"><strong>${html(occurrence.title)}</strong><small>${html(occurrence.path)}</small><small>${diagram.occurrences.length} source reference${diagram.occurrences.length === 1 ? '' : 's'} &nbsp; &#8599; Open in document</small></span></button>`;
    }).join('')}</div>${shown.length ? '' : '<div class="empty-state">No diagrams match these filters.</div>'}`;
  }

  function outline(doc) {
    const container = $('#outline');
    container.hidden = !tocVisible;
    container.innerHTML = '<h2>ON THIS PAGE</h2>' + (sourceMode ? '<p>Source is shown verbatim. Switch to Rendered to navigate sections.</p>' : doc.headings.length ?
      doc.headings.map((heading) => `<button type="button" class="level-${heading.level}" data-anchor="${html(heading.id)}">${html(heading.text)}</button>`).join('') :
      '<p>No section headings in this file.</p>') + (!sourceMode && doc.diagrams.length ? '<h2 style="margin-top:24px">DIAGRAMS</h2>' + doc.diagrams.map((diagram, index) =>
      `<button type="button" data-anchor="${diagram.anchor}">${index + 1}. ${html(diagram.title)}</button>`).join('') : '');
    $('#toc-toggle').setAttribute('aria-expanded', String(tocVisible));
  }

  function sendToFrame(type, detail = {}) {
    frame.contentWindow?.postMessage({ viewer: true, type, ...detail }, '*');
  }

  function renderDocument(doc, params) {
    currentDocument = doc;
    currentAnchor = params.get('section') || '';
    sourceMode = params.get('mode') === 'source';
    const source = assetURL(`originals/${doc.id}`);
    $('#reader-title').textContent = doc.title;
    $('#reader-path').textContent = doc.path;
    $('#open-original').href = location.href.split('#')[0] + documentHref(doc.path);
    $('#download-original').href = source;
    $('#download-original').download = doc.name;
    $('#reader-meta').textContent = `${typeName(doc)} / ${fileSize(doc.size)}${doc.diagrams.length ? ` / ${doc.diagrams.length} diagram images` : ''}`;
    $('#rendered-tab').classList.toggle('active', !sourceMode);
    $('#rendered-tab').setAttribute('aria-pressed', String(!sourceMode));
    $('#source-tab').classList.toggle('active', sourceMode);
    $('#source-tab').setAttribute('aria-pressed', String(sourceMode));
    const key = doc.id + (sourceMode ? '.source' : '');
    frame.title = (sourceMode ? 'Source: ' : '') + doc.title;
    outline(doc);
    if (frame.dataset.document !== key) {
      frame.dataset.document = key;
      frame.contentWindow.location.replace(assetURL('generated/documents/' + key + '.html'));
    } else if (currentAnchor && !sourceMode) sendToFrame('scroll', { anchor: currentAnchor });
  }

  function render() {
    clearTimeout(searchTimer);
    const params = route();
    const doc = documents.get(params.get('doc'));
    const view = params.get('view') || 'home';
    reader.hidden = !doc;
    library.hidden = Boolean(doc);
    currentDocument = doc || null;
    if (params.get('doc') && !doc) {
      library.innerHTML = '<div class="empty-state"><h2>Document not found.</h2><p>This document is not in the current build. Return to the overview or rebuild the library.</p><a href="#">Library overview</a></div>';
    } else if (doc) renderDocument(doc, params);
    else {
      if (view === 'documents') documentList(params);
      else if (view === 'diagrams') diagramList(params);
      else home();
      if (frame.dataset.document) frame.contentWindow.location.replace('about:blank');
      delete frame.dataset.document;
    }
    $('#breadcrumb').textContent = `Workspace / ${doc ? doc.path : view === 'diagrams' ? 'Diagram atlas' : view === 'documents' ? params.get('category') || 'All documents' : 'Overview'}`;
    $('#search').value = params.get('q') || '';
    document.title = (doc ? doc.title : data.title) + ' | ' + data.workspace;
    document.querySelectorAll('[data-nav]').forEach((link) => {
      const active = !doc && link.dataset.nav === view;
      link.classList.toggle('active', active);
      if (active) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    renderTree(params.get('q') || '');
    $('#sidebar').classList.remove('open');
    $('#menu').setAttribute('aria-expanded', 'false');
  }

  function openImage(id, title) {
    if (!diagrams.has(id)) { notify('This diagram is not in the current build. Rebuild the viewer.'); return; }
    $('#image-title').textContent = title;
    $('#dialog-image').src = diagramURL(id);
    $('#dialog-image').alt = title;
    $('#download-png').href = diagramURL(id);
    $('#download-png').download = `${id}.png`;
    $('#download-svg').href = diagramURL(id, 'svg');
    $('#download-svg').download = `${id}.svg`;
    zoom = 100;
    updateZoom();
    $('#image-dialog').showModal();
  }

  function updateZoom() {
    $('#dialog-image').style.width = zoom + '%';
    $('#zoom-label').textContent = zoom + '%';
    $('#zoom-out').disabled = zoom <= 25;
    $('#zoom-in').disabled = zoom >= 400;
  }

  window.addEventListener('hashchange', render);
  $('.skip-link').addEventListener('click', (event) => {
    event.preventDefault();
    $('#main').focus();
  });
  frame.addEventListener('load', () => {
    if (currentAnchor && !sourceMode) sendToFrame('scroll', { anchor: currentAnchor });
  });
  window.addEventListener('message', (event) => {
    if (event.source !== frame.contentWindow || !event.data?.viewer) return;
    const message = event.data;
    if (message.type === 'navigate' && documents.has(message.path)) navigate({ doc: message.path, ...(message.anchor ? { section: message.anchor } : {}) });
    else if (message.type === 'anchor' && currentDocument) navigate({ doc: currentDocument.path, section: message.anchor });
    else if (message.type === 'image') openImage(message.id, message.title);
    else if (message.type === 'download' && diagrams.has(message.id) && ['png', 'svg'].includes(message.format)) {
      const link = document.createElement('a');
      link.href = diagramURL(message.id, message.format);
      link.download = `${message.id}.${message.format}`;
      link.click();
    }
    else if (message.type === 'unavailable') notify(`This link is outside the indexed source files or its target is missing: ${message.href}`);
  });
  $('#file-tree').addEventListener('click', (event) => {
    const button = event.target.closest('[data-path]');
    if (button) navigate({ doc: button.dataset.path });
  });
  library.addEventListener('change', (event) => {
    if (!['category-filter', 'type-filter'].includes(event.target.id)) return;
    const params = route();
    const key = event.target.id === 'category-filter' ? 'category' : 'type';
    if (event.target.value) params.set(key, event.target.value);
    else params.delete(key);
    navigate(Object.fromEntries(params));
  });
  library.addEventListener('click', (event) => {
    const card = event.target.closest('[data-diagram]');
    if (card) navigate({ doc: card.dataset.occurrencePath, section: card.dataset.occurrenceAnchor });
  });
  $('#outline').addEventListener('click', (event) => {
    const button = event.target.closest('[data-anchor]');
    if (button && currentDocument) navigate({ doc: currentDocument.path, section: button.dataset.anchor });
  });
  $('#search').addEventListener('input', (event) => {
    clearTimeout(searchTimer);
    const value = event.target.value;
    searchTimer = setTimeout(() => {
      const params = route();
      params.delete('doc');
      params.delete('section');
      params.delete('mode');
      if (params.get('view') !== 'diagrams') params.set('view', 'documents');
      if (value) params.set('q', value);
      else params.delete('q');
      navigate(Object.fromEntries(params), true);
    }, 180);
  });
  $('#search').addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      clearTimeout(searchTimer);
      event.target.value = '';
      navigate({ view: 'documents' }, true);
    }
  });
  document.addEventListener('keydown', (event) => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(event.target.tagName) || event.target.isContentEditable;
    if ((event.key === '/' && !typing) || ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k')) {
      event.preventDefault();
      if (matchMedia('(max-width: 850px)').matches) {
        $('#sidebar').classList.add('open');
        $('#menu').setAttribute('aria-expanded', 'true');
      }
      $('#search').focus();
    }
    if (event.key === 'Escape') {
      $('#sidebar').classList.remove('open');
      $('#menu').setAttribute('aria-expanded', 'false');
    }
  });
  $('#rendered-tab').addEventListener('click', () => {
    const params = route();
    params.delete('mode');
    navigate(Object.fromEntries(params));
  });
  $('#source-tab').addEventListener('click', () => {
    const params = route();
    params.set('mode', 'source');
    navigate(Object.fromEntries(params));
  });
  $('#toc-toggle').addEventListener('click', () => { tocVisible = !tocVisible; outline(currentDocument); });
  $('#print').addEventListener('click', () => sendToFrame('print'));
  $('#collapse').addEventListener('click', () => $('#file-tree').querySelectorAll('details').forEach((detail) => { detail.open = false; }));
  $('#menu').addEventListener('click', () => {
    const open = $('#sidebar').classList.toggle('open');
    $('#menu').setAttribute('aria-expanded', String(open));
  });
  $('#close-image').addEventListener('click', () => $('#image-dialog').close());
  $('#zoom-in').addEventListener('click', () => { zoom = Math.min(400, zoom + 25); updateZoom(); });
  $('#zoom-out').addEventListener('click', () => { zoom = Math.max(25, zoom - 25); updateZoom(); });
  $('#zoom-fit').addEventListener('click', () => { zoom = 100; updateZoom(); });
  $('#document-count').textContent = data.documents.length;
  $('#diagram-count').textContent = data.diagrams.length;
  $('#workspace-label').textContent = 'WORKSPACE / ' + data.workspace.toUpperCase();
  $('#library-title').textContent = data.title;
  $('#source-label').textContent = 'SELF-CONTAINED HTML';
  $('#source-label').title = 'All documents and images are embedded in this file';
  $('#download-original').title = 'Download the original file, with its exact source bytes';
  $('#library-footer').textContent = data.title.toUpperCase();
  $('#build-date').textContent = 'INDEXED ' + new Date(data.builtAt).toLocaleDateString('en-AU', { day: '2-digit', month: 'short', year: 'numeric' }).toUpperCase();
  render();
})();
