import React, { useState, useEffect } from 'react';
import { 
  Sparkles, 
  Cloud, 
  Eye, 
  Code, 
  AlertCircle, 
  Laptop,
  ScanEye
} from 'lucide-react';

import Canvas from './components/Canvas';
import Preview from './components/Preview';
import CodeView from './components/CodeView';
import PipelineView from './components/PipelineView';
import ChatBar from './components/ChatBar';
import UploadModal from './components/UploadModal';
import LegendModal from './components/LegendModal';
import { useGenerator } from './hooks/useGenerator';

export default function App() {
  const [activeTab, setActiveTab] = useState('preview'); // 'preview' | 'code' | 'pipeline'
  const [lastImage, setLastImage] = useState(null); // the sketch last generated from
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [isLegendOpen, setIsLegendOpen] = useState(false);
  const [engineStatus, setEngineStatus] = useState(null);

  const {
    code,
    isStreaming,
    error,
    selectedEngine,
    setSelectedEngine,
    generateFromSketch,
    refineCode,
    stopGeneration,
  } = useGenerator();

  // Refresh engine status on mount and whenever the engine changes, so
  // starting Ollama mid-session is picked up without a page reload.
  useEffect(() => {
    let cancelled = false;
    fetch('/api/status')
      .then((res) => res.json())
      .then((data) => {
        if (!cancelled) setEngineStatus(data);
      })
      .catch((err) => console.error('Failed to fetch backend status:', err));
    return () => {
      cancelled = true;
    };
  }, [selectedEngine]);

  // Whether generation can proceed at all. `null` means status is not known
  // yet - treat that as usable rather than blocking the user behind a request
  // that may simply be slow. Gemini is always usable because a missing key
  // degrades to the built-in demo component rather than failing; Ollama has no
  // such fallback.
  const engineAvailable = (engine) => {
    if (!engineStatus) return true;
    return engine === 'ollama' ? engineStatus.ollama_available : true;
  };

  // The classical pipeline runs in the backend with no model or network, so it
  // has no availability to report.

  // Amber distinguishes "works, but not really generating" from "ready".
  const statusDotClass = (engine) => {
    if (engine === 'cv') return 'bg-emerald-400';
    if (!engineStatus) return 'bg-slate-600';
    if (engine === 'ollama') {
      return engineStatus.ollama_available ? 'bg-emerald-400' : 'bg-rose-500';
    }
    if (engineStatus.gemini_available) return 'bg-emerald-400';
    return engineStatus.demo_mode ? 'bg-amber-400' : 'bg-rose-500';
  };

  const engineTitle = (engine) => {
    if (engine === 'cv') {
      return 'Classical OpenCV pipeline: contours, Hough lines and shape rules. No model, no network.';
    }
    if (!engineStatus) return 'Checking availability...';
    if (engine === 'ollama') {
      return engineStatus.ollama_available
        ? `Ollama running. Models: ${engineStatus.ollama_models.join(', ') || 'none pulled'}`
        : 'Ollama is not reachable on port 11434. Run: ollama serve';
    }
    return engineStatus.gemini_available
      ? 'Gemini API key configured'
      : 'No GEMINI_API_KEY set - generation will serve the built-in demo component';
  };

  // `source` is the image before any cleanup: the upload dialog sends a
  // flattened photo on to generation, but the pipeline view wants the original.
  const handleGenerateFromImage = (base64Image, source = base64Image) => {
    setLastImage(source);
    generateFromSketch(base64Image);
  };

  return (
    <div className="flex flex-col h-screen w-screen overflow-hidden bg-slate-950 text-slate-100">
      {/* App Top Navbar */}
      <header className="h-14 border-b border-slate-800 bg-slate-900/90 backdrop-blur px-4 flex items-center justify-between shrink-0 z-10">
        {/* Left: Brand Identity */}
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-indigo-500 to-indigo-700 flex items-center justify-center shadow-md shadow-indigo-500/20">
            <Sparkles className="w-4 h-4 text-white" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-white flex items-center gap-2">
              Wireframe to Web
              <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                v1.0
              </span>
              {engineStatus?.demo_mode && (
                <span
                  className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/20"
                  title="No GEMINI_API_KEY in backend/.env - generation returns a canned demo component, not model output"
                >
                  Demo Mode
                </span>
              )}
            </h1>
            <p className="text-[10px] text-slate-400">Sketch-to-Tailwind Component Generator</p>
          </div>
        </div>

        {/* Right: Engine Selector & System Status */}
        <div className="flex items-center gap-3">
          {/* Engine Selector */}
          <div className="flex items-center gap-1 bg-slate-950 p-1 rounded-xl border border-slate-800 text-xs">
            {/* Classical computer vision */}
            <button
              onClick={() => setSelectedEngine('cv')}
              title={engineTitle('cv')}
              className={`px-3 py-1 rounded-lg font-semibold flex items-center gap-1.5 transition ${
                selectedEngine === 'cv'
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <span className={`w-1.5 h-1.5 rounded-full ${statusDotClass('cv')}`} />
              <ScanEye className="w-3.5 h-3.5 text-emerald-400" />
              <span>Classical CV</span>
            </button>

            {/* Gemini */}
            <button
              onClick={() => setSelectedEngine('gemini')}
              title={engineTitle('gemini')}
              className={`px-3 py-1 rounded-lg font-semibold flex items-center gap-1.5 transition disabled:opacity-40 disabled:cursor-not-allowed ${
                selectedEngine === 'gemini'
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <span className={`w-1.5 h-1.5 rounded-full ${statusDotClass('gemini')}`} />
              <Cloud className="w-3.5 h-3.5" />
              <span>Gemini Flash</span>
            </button>

            {/* Ollama Local GPU */}
            <button
              onClick={() => setSelectedEngine('ollama')}
              disabled={!engineAvailable('ollama') && selectedEngine !== 'ollama'}
              title={engineTitle('ollama')}
              className={`px-3 py-1 rounded-lg font-semibold flex items-center gap-1.5 transition disabled:opacity-40 disabled:cursor-not-allowed ${
                selectedEngine === 'ollama'
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <span className={`w-1.5 h-1.5 rounded-full ${statusDotClass('ollama')}`} />
              <Laptop className="w-3.5 h-3.5 text-emerald-400" />
              <span>Local Ollama (Local GPU)</span>
            </button>
          </div>
        </div>
      </header>

      {/* Error Notification Banner */}
      {error && (
        <div className="px-4 py-2 bg-rose-500/10 border-b border-rose-500/20 text-rose-300 text-xs flex items-center justify-between shrink-0">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-rose-400" />
            <span>{error}</span>
          </div>
        </div>
      )}

      {/* Main Split Layout */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Pane: Drawing Studio (50%) */}
        <div className="w-1/2 h-full flex flex-col">
          <Canvas
            onGenerate={handleGenerateFromImage}
            onStop={stopGeneration}
            isGenerating={isStreaming}
            canGenerate={engineAvailable(selectedEngine)}
            onOpenUpload={() => setIsUploadOpen(true)}
            onOpenLegend={() => setIsLegendOpen(true)}
          />
        </div>

        {/* Right Pane: Live Preview & Code View (50%) */}
        <div className="w-1/2 h-full flex flex-col bg-slate-900 border-l border-slate-800">
          {/* Tabs Bar */}
          <div className="px-4 pt-2 bg-slate-900 border-b border-slate-800 flex items-center justify-between shrink-0">
            <div className="flex items-center gap-2">
              <button
                onClick={() => setActiveTab('preview')}
                className={`px-4 py-2 border-b-2 font-semibold text-xs flex items-center gap-1.5 transition ${
                  activeTab === 'preview'
                    ? 'border-indigo-500 text-indigo-400'
                    : 'border-transparent text-slate-400 hover:text-slate-200'
                }`}
              >
                <Eye className="w-4 h-4" />
                <span>Live Preview</span>
              </button>
              <button
                onClick={() => setActiveTab('code')}
                className={`px-4 py-2 border-b-2 font-semibold text-xs flex items-center gap-1.5 transition ${
                  activeTab === 'code'
                    ? 'border-indigo-500 text-indigo-400'
                    : 'border-transparent text-slate-400 hover:text-slate-200'
                }`}
              >
                <Code className="w-4 h-4" />
                <span>Tailwind HTML</span>
              </button>
              <button
                onClick={() => setActiveTab('pipeline')}
                className={`px-4 py-2 border-b-2 font-semibold text-xs flex items-center gap-1.5 transition ${
                  activeTab === 'pipeline'
                    ? 'border-indigo-500 text-indigo-400'
                    : 'border-transparent text-slate-400 hover:text-slate-200'
                }`}
              >
                <ScanEye className="w-4 h-4" />
                <span>CV Pipeline</span>
              </button>
            </div>
          </div>

          {/* Active Tab View */}
          <div className="flex-1 overflow-hidden">
            {activeTab === 'preview' && <Preview code={code} isStreaming={isStreaming} />}
            {activeTab === 'code' && <CodeView code={code} />}
            {activeTab === 'pipeline' && <PipelineView image={lastImage} />}
          </div>

          {/* Bottom Chat Refinement Panel */}
          <ChatBar
            onRefine={refineCode}
            isGenerating={isStreaming}
            disabled={!code}
          />
        </div>
      </div>

      {/* Modals */}
      <UploadModal
        isOpen={isUploadOpen}
        onClose={() => setIsUploadOpen(false)}
        onSelectImage={handleGenerateFromImage}
      />
      <LegendModal
        isOpen={isLegendOpen}
        onClose={() => setIsLegendOpen(false)}
      />
    </div>
  );
}
