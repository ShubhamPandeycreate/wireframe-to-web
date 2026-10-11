const TAILWIND_CDN = 'https://cdn.tailwindcss.com';
const FONT_HREF =
  'https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap';

const EMPTY_STATE = `<div class="flex items-center justify-center min-h-screen text-slate-400 font-medium">No component generated yet</div>`;

/**
 * Wrap a generated component in a full HTML document.
 *
 * @param {string} code    the generated component markup
 * @param {object} options
 * @param {string} options.title      document title
 * @param {string} options.bodyClass  class applied to <body>
 * @param {string} options.extraCss   additional styles
 */
function buildDocument(code, { title, bodyClass = '', extraCss = '' } = {}) {
  return `<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>${title}</title>
    <script src="${TAILWIND_CDN}"></script>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="${FONT_HREF}" rel="stylesheet">
    <style>
      body {
        font-family: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;
        margin: 0;
        padding: 0;
      }
      ${extraCss}
    </style>
  </head>
  <body${bodyClass ? ` class="${bodyClass}"` : ''}>
${code || EMPTY_STATE}
  </body>
</html>`;
}

/** Document rendered inside the in-app preview iframe. */
export function buildPreviewDocument(code) {
  return buildDocument(code, {
    title: 'Live Preview Sandbox',
    extraCss: `
      body { background-color: transparent; }
      /* Custom scrollbars */
      ::-webkit-scrollbar { width: 6px; height: 6px; }
      ::-webkit-scrollbar-track { background: transparent; }
      ::-webkit-scrollbar-thumb { background: rgba(148, 163, 184, 0.4); border-radius: 4px; }
    `,
  });
}

/** Standalone document for the pop-out tab and the download button. */
export function buildExportDocument(code) {
  return buildDocument(code, {
    title: 'Generated Component Preview',
    bodyClass: 'bg-slate-50',
  });
}

/**
 * Open HTML in a new tab via a blob: URL.
 *
 * A blob: URL carries an opaque origin, so the generated markup cannot reach
 * back into this app the way an about:blank + document.write window can.
 */
export function openHtmlInNewTab(html) {
  const url = URL.createObjectURL(new Blob([html], { type: 'text/html' }));
  window.open(url, '_blank', 'noopener');
  // Release once the new tab has had time to load.
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}
