(() => {
  const send = (type, detail) => {
    if (parent !== window) parent.postMessage({ viewer: true, type, ...detail }, '*');
  };
  document.addEventListener('click', (event) => {
    const diagram = event.target.closest('[data-viewer-image]');
    if (diagram) {
      send('image', { id: diagram.dataset.viewerImage, title: diagram.querySelector('img').alt });
      return;
    }
    const link = event.target.closest('a');
    if (!link) return;
    if (link.dataset.viewerDownload && parent !== window) {
      event.preventDefault();
      send('download', { id: link.dataset.viewerDownload, format: link.dataset.format });
    } else if (link.dataset.viewerUnavailable) {
      event.preventDefault();
      send('unavailable', { href: link.dataset.viewerUnavailable });
    } else if (link.dataset.viewerPath && parent !== window && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
      event.preventDefault();
      send('navigate', { path: link.dataset.viewerPath, anchor: link.dataset.viewerAnchor });
    } else if (link.getAttribute('href')?.startsWith('#') && parent !== window) {
      event.preventDefault();
      send('anchor', { anchor: decodeURIComponent(link.getAttribute('href').slice(1)) });
    }
  });
  window.addEventListener('message', (event) => {
    if (event.source !== parent || !event.data?.viewer) return;
    if (event.data.type === 'scroll') {
      const element = document.getElementById(event.data.anchor);
      if (!element) return;
      const panel = element.closest('[role="tabpanel"],.tab-panel,.report-tab-panel');
      if (panel && !panel.checkVisibility()) {
        const tab = [...document.querySelectorAll('[aria-controls],[data-tab],[data-target]')].find((item) =>
          [item.getAttribute('aria-controls'), item.dataset.tab, item.dataset.target].includes(panel.id));
        tab?.click();
      }
      let ancestor = element.parentElement;
      while (ancestor) {
        if (ancestor.tagName === 'DETAILS') ancestor.open = true;
        ancestor = ancestor.parentElement;
      }
      element.scrollIntoView({ behavior: 'instant', block: 'start' });
    } else if (event.data.type === 'print') {
      window.print();
    }
  });
})();
