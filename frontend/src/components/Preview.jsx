import React, { useState, useEffect, useRef } from 'react';
import { Monitor, Tablet, Smartphone, ExternalLink, RefreshCw } from 'lucide-react';

export default function Preview({ code, isStreaming }) {
  const [viewport, setViewport] = useState('desktop'); // 'desktop' | 'tablet' | 'mobile'
  const iframeRef = useRef(null);
  const debounceTimerRef = useRef(null);

  // Debounced iframe update
  useEffect(() => {
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current);
    }

    const updateIframeContent = () => {
      const iframe = iframeRef.current;
      if (!iframe) return;

      const htmlContent = `
        <!DOCTYPE html>
        <html lang="en">
          <head>
            <meta charset="UTF-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <script src="https://cdn.tailwindcss.com"></script>
            <link rel="preconnect" href="https://fonts.googleapis.com">
            <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
            <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
            <style>
              body {
                font-family: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;
                margin: 0;
                padding: 0;
                background-color: transparent;
              }
              /* Custom scrollbars */
              ::-webkit-scrollbar { width: 6px; height: 6px; }
              ::-webkit-scrollbar-track { background: transparent; }
              ::-webkit-scrollbar-thumb { background: rgba(148, 163, 184, 0.4); border-radius: 4px; }
            </style>
          </head>
          <body>
            ${code || '<div class="flex items-center justify-center min-h-screen text-slate-400 font-medium">No component generated yet</div>'}
          </body>
        </html>
      `;

      iframe.srcdoc = htmlContent;
    };

    // If streaming, debounce slightly (120ms); if finished or static, update immediately
    const delay = isStreaming ? 120 : 0;
    debounceTimerRef.current = setTimeout(updateIframeContent, delay);

    return () => {
      if (debounceTimerRef.current) {
        clearTimeout(debounceTimerRef.current);
      }
    };
  }, [code, isStreaming]);

  const openInNewTab = () => {
    if (!code) return;
    const newWindow = window.open();
    if (newWindow) {
      newWindow.document.write(`
        <!DOCTYPE html>
        <html>
          <head>
            <title>Generated Component Preview</title>
            <script src="https://cdn.tailwindcss.com"></script>
            <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
            <style>body { font-family: 'Plus Jakarta Sans', sans-serif; margin: 0; padding: 0; }</style>
          </head>
          <body>${code}</body>
        </html>
      `);
      newWindow.document.close();
    }
  };

  const getViewportWidth = () => {
    switch (viewport) {
      case 'mobile':
        return 'w-[375px]';
      case 'tablet':
        return 'w-[768px]';
      default:
        return 'w-full';
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-950">
      {/* Viewport & Controls Bar */}
      <div className="px-4 py-2 bg-slate-900 border-b border-slate-800 flex items-center justify-between">
        {/* Device Switchers */}
        <div className="flex items-center gap-1 bg-slate-950/80 p-1 rounded-lg border border-slate-800">
          <button
            onClick={() => setViewport('desktop')}
            className={`px-2.5 py-1 rounded text-xs font-semibold flex items-center gap-1.5 transition ${
              viewport === 'desktop' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'
            }`}
            title="Desktop View (100%)"
          >
            <Monitor className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Desktop</span>
          </button>
          <button
            onClick={() => setViewport('tablet')}
            className={`px-2.5 py-1 rounded text-xs font-semibold flex items-center gap-1.5 transition ${
              viewport === 'tablet' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'
            }`}
            title="Tablet View (768px)"
          >
            <Tablet className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Tablet</span>
          </button>
          <button
            onClick={() => setViewport('mobile')}
            className={`px-2.5 py-1 rounded text-xs font-semibold flex items-center gap-1.5 transition ${
              viewport === 'mobile' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-slate-200'
            }`}
            title="Mobile View (375px)"
          >
            <Smartphone className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Mobile</span>
          </button>
        </div>

        {/* Live indicator & Popout */}
        <div className="flex items-center gap-2">
          {isStreaming && (
            <span className="flex items-center gap-1.5 text-xs text-amber-400 font-medium px-2 py-0.5 bg-amber-400/10 rounded-full border border-amber-400/20">
              <RefreshCw className="w-3 h-3 animate-spin" />
              Streaming...
            </span>
          )}
          <button
            onClick={openInNewTab}
            disabled={!code}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 disabled:opacity-40 transition"
            title="Open in New Tab"
          >
            <ExternalLink className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Frame Container */}
      <div className="flex-1 p-4 bg-slate-950/90 overflow-auto flex justify-center items-start">
        {!code && !isStreaming ? (
          <div className="h-full flex flex-col items-center justify-center text-center p-8 text-slate-500">
            <Monitor className="w-12 h-12 mb-3 text-slate-700 stroke-1" />
            <h3 className="text-sm font-semibold text-slate-400">Live Preview Sandbox</h3>
            <p className="text-xs text-slate-500 max-w-sm mt-1">
              Draw a sketch on the canvas or load a preset, then click "Generate Code" to preview the live Tailwind component here.
            </p>
          </div>
        ) : (
          <div
            className={`h-full ${getViewportWidth()} bg-white rounded-xl shadow-2xl overflow-hidden border border-slate-800 transition-all duration-300 relative`}
          >
            <iframe
              ref={iframeRef}
              title="Live Preview Sandbox"
              sandbox="allow-scripts allow-same-origin"
              className="w-full h-full border-none bg-white"
            />
          </div>
        )}
      </div>
    </div>
  );
}
