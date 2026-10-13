import React, { useEffect, useState } from 'react';
import { ScanEye, RefreshCw } from 'lucide-react';

/**
 * Every intermediate image the classical pipeline produced for the sketch that
 * was last generated from. The pictures come from the backend running the real
 * pipeline, so this shows what ran rather than a reconstruction of it.
 */
export default function PipelineView({ image }) {
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    if (!image) return;
    let cancelled = false;
    setIsLoading(true);
    setError(null);

    fetch('/api/pipeline', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ image }),
    })
      .then(async (res) => {
        if (!res.ok) {
          // The backend explains why, e.g. "too detailed to be a wireframe".
          const body = await res.json().catch(() => ({}));
          throw new Error(body.detail || `Server error: HTTP ${res.status}`);
        }
        return res.json();
      })
      .then((data) => {
        if (!cancelled) setResult(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [image]);

  if (!image) {
    return (
      <div className="h-full flex flex-col items-center justify-center text-center p-8 text-slate-500 bg-slate-950">
        <ScanEye className="w-12 h-12 mb-3 text-slate-700 stroke-1" />
        <h3 className="text-sm font-semibold text-slate-400">Pipeline Stages</h3>
        <p className="text-xs text-slate-500 max-w-sm mt-1">
          Generate from a sketch or a photo, then come back here to see every
          step the computer-vision pipeline took on it.
        </p>
      </div>
    );
  }

  return (
    <div className="h-full overflow-y-auto bg-slate-950 p-4 flex flex-col gap-4">
      {isLoading && (
        <div className="flex items-center gap-2 text-xs font-semibold text-indigo-300">
          <RefreshCw className="w-4 h-4 animate-spin" />
          <span>Running the pipeline...</span>
        </div>
      )}
      {error && <p className="text-xs text-rose-300">{error}</p>}

      {result && (
        <>
          {/* What was found, with the colours used in the last stage */}
          <div className="shrink-0 flex flex-wrap items-center gap-2 text-[11px]">
            {Object.entries(result.counts).map(([kind, count]) => (
              <span
                key={kind}
                className="px-2 py-1 rounded-lg bg-slate-900 border border-slate-800 text-slate-200 flex items-center gap-1.5"
              >
                <span
                  className="w-2.5 h-2.5 rounded-sm"
                  style={{ backgroundColor: result.legend[kind] }}
                />
                {count} {kind}
              </span>
            ))}
            {Object.keys(result.counts).length === 0 && (
              <span className="text-slate-500">No elements detected.</span>
            )}
          </div>

          {result.stages.map((stage, index) => (
            <figure
              key={stage.name}
              className="shrink-0 rounded-xl border border-slate-800 bg-slate-900 overflow-hidden"
            >
              <figcaption className="px-3 py-2 border-b border-slate-800">
                <span className="text-xs font-bold text-slate-100">
                  {index + 1}. {stage.name}
                </span>
                <p className="text-[11px] text-slate-400 mt-0.5">{stage.caption}</p>
              </figcaption>
              {stage.image && (
                <img src={stage.image} alt={stage.name} className="w-full bg-white" />
              )}
            </figure>
          ))}
        </>
      )}
    </div>
  );
}
