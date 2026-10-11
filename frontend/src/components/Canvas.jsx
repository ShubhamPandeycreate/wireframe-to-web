import React, { useRef, useState, useEffect, useCallback } from 'react';
import { 
  Pencil, 
  Eraser, 
  RotateCcw, 
  RotateCw, 
  Trash2, 
  Sparkles, 
  Grid, 
  Layers,
  Upload,
  BookOpen,
  Square
} from 'lucide-react';

// Depth of the undo stack. Each level holds a full-resolution PNG snapshot.
const MAX_HISTORY = 20;

export default function Canvas({ 
  onGenerate, 
  onStop,
  isGenerating, 
  canGenerate = true,
  onOpenUpload, 
  onOpenLegend 
}) {
  const canvasRef = useRef(null);
  const [isDrawing, setIsDrawing] = useState(false);
  const [tool, setTool] = useState('pencil'); // 'pencil' | 'eraser'
  const [lineWidth, setLineWidth] = useState(4);
  const [showGrid, setShowGrid] = useState(true);
  const [history, setHistory] = useState([]);
  const [historyStep, setHistoryStep] = useState(-1);
  const restoreTokenRef = useRef(0);

  // Initialize canvas
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    // Set internal resolution
    canvas.width = 1024;
    canvas.height = 1024;

    // Fill white background
    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Save initial blank state
    saveState();
  }, []);

  const saveState = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const dataUrl = canvas.toDataURL('image/png');
    // Each entry is a full 1024x1024 PNG data URL, pushed once per stroke, so
    // the stack has to be bounded or a long session eats hundreds of MB.
    setHistory((prev) =>
      [...prev.slice(0, historyStep + 1), dataUrl].slice(-MAX_HISTORY)
    );
    // Clamped the same way the array is trimmed, so the pointer cannot drift
    // past the end once the stack is full.
    setHistoryStep((prev) => Math.min(prev + 1, MAX_HISTORY - 1));
  }, [historyStep]);

  const undo = () => {
    if (historyStep > 0) {
      const prevStep = historyStep - 1;
      restoreState(history[prevStep]);
      setHistoryStep(prevStep);
    }
  };

  const redo = () => {
    if (historyStep < history.length - 1) {
      const nextStep = historyStep + 1;
      restoreState(history[nextStep]);
      setHistoryStep(nextStep);
    }
  };

  const restoreState = (dataUrl) => {
    const canvas = canvasRef.current;
    if (!canvas || !dataUrl) return;
    const ctx = canvas.getContext('2d');
    const img = new Image();
    // Decoding is async, so two fast undo clicks can finish out of order and
    // leave the canvas a step behind. Only the newest restore may paint.
    const token = ++restoreTokenRef.current;
    img.onload = () => {
      if (token !== restoreTokenRef.current) return;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0);
    };
    img.src = dataUrl;
  };

  const clearCanvas = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    saveState();
  };

  // Coordinate helper
  const getCoordinates = (e) => {
    const canvas = canvasRef.current;
    const rect = canvas.getBoundingClientRect();
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;

    let clientX = e.clientX;
    let clientY = e.clientY;

    if (e.touches && e.touches.length > 0) {
      clientX = e.touches[0].clientX;
      clientY = e.touches[0].clientY;
    }

    return {
      x: (clientX - rect.left) * scaleX,
      y: (clientY - rect.top) * scaleY,
    };
  };

  const startDrawing = (e) => {
    e.preventDefault();
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    const { x, y } = getCoordinates(e);

    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.lineWidth = lineWidth;
    ctx.strokeStyle = tool === 'eraser' ? '#FFFFFF' : '#0F172A';

    setIsDrawing(true);
  };

  const draw = (e) => {
    if (!isDrawing) return;
    e.preventDefault();
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    const { x, y } = getCoordinates(e);

    ctx.lineTo(x, y);
    ctx.stroke();
  };

  const stopDrawing = () => {
    if (!isDrawing) return;
    setIsDrawing(false);
    saveState();
  };

  const handleGenerateClick = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const base64Image = canvas.toDataURL('image/png');
    onGenerate(base64Image);
  };

  // Quick Preset Drawer
  const loadPreset = (type) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    // Reset background
    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.strokeStyle = '#0F172A';
    ctx.lineWidth = 4;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    if (type === 'hero') {
      // Navbar
      ctx.strokeRect(60, 60, 904, 70);
      ctx.strokeText("LOGO", 90, 105);
      ctx.strokeRect(780, 75, 150, 42); // Nav CTA

      // Hero Title (parallel lines)
      ctx.beginPath();
      ctx.moveTo(100, 260); ctx.lineTo(600, 260);
      ctx.moveTo(100, 310); ctx.lineTo(500, 310);
      ctx.moveTo(100, 370); ctx.lineTo(400, 370);
      ctx.stroke();

      // CTA Button
      ctx.strokeRect(100, 440, 220, 60);

      // Hero Image Box with X
      ctx.strokeRect(580, 220, 380, 320);
      ctx.beginPath();
      ctx.moveTo(580, 220); ctx.lineTo(960, 540);
      ctx.moveTo(960, 220); ctx.lineTo(580, 540);
      ctx.stroke();

      // 3 Feature Cards
      const cardWidth = 270;
      for (let i = 0; i < 3; i++) {
        const x = 60 + i * (cardWidth + 47);
        ctx.strokeRect(x, 620, cardWidth, 320);
        // Box internal Image
        ctx.strokeRect(x + 20, 640, cardWidth - 40, 140);
        ctx.beginPath();
        ctx.moveTo(x + 20, 640); ctx.lineTo(x + cardWidth - 20, 780);
        ctx.moveTo(x + cardWidth - 20, 640); ctx.lineTo(x + 20, 780);
        // Lines
        ctx.moveTo(x + 20, 820); ctx.lineTo(x + 180, 820);
        ctx.moveTo(x + 20, 860); ctx.lineTo(x + 220, 860);
        ctx.stroke();
      }
    } else if (type === 'pricing') {
      // Title
      ctx.beginPath();
      ctx.moveTo(350, 100); ctx.lineTo(674, 100);
      ctx.moveTo(400, 140); ctx.lineTo(624, 140);
      ctx.stroke();

      // 3 Pricing Cards
      const cardWidth = 270;
      for (let i = 0; i < 3; i++) {
        const x = 60 + i * (cardWidth + 47);
        ctx.strokeRect(x, 220, cardWidth, 680);
        // Header
        ctx.beginPath();
        ctx.moveTo(x + 30, 280); ctx.lineTo(x + 160, 280);
        ctx.moveTo(x + 30, 340); ctx.lineTo(x + 120, 340);
        // Feature check lines
        ctx.moveTo(x + 30, 420); ctx.lineTo(x + 220, 420);
        ctx.moveTo(x + 30, 470); ctx.lineTo(x + 200, 470);
        ctx.moveTo(x + 30, 520); ctx.lineTo(x + 230, 520);
        ctx.moveTo(x + 30, 570); ctx.lineTo(x + 190, 570);
        ctx.stroke();
        // Button
        ctx.strokeRect(x + 30, 780, cardWidth - 60, 60);
      }
    } else if (type === 'login') {
      // Center Card
      ctx.strokeRect(280, 180, 464, 660);
      // Title
      ctx.beginPath();
      ctx.moveTo(380, 260); ctx.lineTo(644, 260);
      ctx.stroke();
      // Form Inputs
      ctx.strokeRect(330, 350, 364, 55); // Email
      ctx.strokeRect(330, 450, 364, 55); // Password
      // Submit Button
      ctx.strokeRect(330, 560, 364, 60);
      // Social login divider & buttons
      ctx.strokeRect(330, 680, 170, 50);
      ctx.strokeRect(524, 680, 170, 50);
    }

    saveState();
  };

  return (
    <div className="flex flex-col h-full bg-slate-900 border-r border-slate-800">
      {/* Header Toolbar */}
      <div className="p-3 border-b border-slate-800 flex items-center justify-between gap-2 flex-wrap">
        <div className="flex items-center gap-1">
          {/* Pencil */}
          <button
            onClick={() => setTool('pencil')}
            className={`p-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition ${
              tool === 'pencil' 
                ? 'bg-indigo-600 text-white shadow-sm' 
                : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
            }`}
            title="Pen Tool"
          >
            <Pencil className="w-4 h-4" />
            <span>Draw</span>
          </button>

          {/* Eraser */}
          <button
            onClick={() => setTool('eraser')}
            className={`p-2 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition ${
              tool === 'eraser' 
                ? 'bg-indigo-600 text-white shadow-sm' 
                : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'
            }`}
            title="Eraser Tool"
          >
            <Eraser className="w-4 h-4" />
            <span>Erase</span>
          </button>

          <div className="h-4 w-px bg-slate-800 mx-1" />

          {/* Brush Thickness */}
          <div className="flex items-center gap-1 bg-slate-800/80 p-1 rounded-lg">
            {[2, 4, 8].map((size) => (
              <button
                key={size}
                onClick={() => setLineWidth(size)}
                className={`w-6 h-6 rounded flex items-center justify-center transition ${
                  lineWidth === size ? 'bg-slate-700 text-indigo-400' : 'text-slate-400 hover:text-white'
                }`}
                title={`Brush size ${size}px`}
              >
                <div 
                  className="rounded-full bg-current" 
                  style={{ width: `${size * 1.5}px`, height: `${size * 1.5}px` }} 
                />
              </button>
            ))}
          </div>

          <div className="h-4 w-px bg-slate-800 mx-1" />

          {/* Undo / Redo */}
          <button
            onClick={undo}
            disabled={historyStep <= 0}
            className="p-2 rounded-lg text-slate-400 hover:bg-slate-800 hover:text-slate-200 disabled:opacity-40 transition"
            title="Undo (Ctrl+Z)"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
          <button
            onClick={redo}
            disabled={historyStep >= history.length - 1}
            className="p-2 rounded-lg text-slate-400 hover:bg-slate-800 hover:text-slate-200 disabled:opacity-40 transition"
            title="Redo (Ctrl+Y)"
          >
            <RotateCw className="w-4 h-4" />
          </button>

          {/* Clear */}
          <button
            onClick={clearCanvas}
            className="p-2 rounded-lg text-slate-400 hover:bg-rose-950/50 hover:text-rose-400 transition"
            title="Clear Canvas"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-2">
          {/* Legend Guide */}
          <button
            onClick={onOpenLegend}
            className="p-2 rounded-lg text-slate-400 hover:bg-slate-800 hover:text-slate-200 text-xs flex items-center gap-1.5 transition"
            title="Supported Wireframe Symbols"
          >
            <BookOpen className="w-4 h-4 text-emerald-400" />
            <span>Guide</span>
          </button>

          {/* Upload Paper Modal */}
          <button
            onClick={onOpenUpload}
            className="p-2 rounded-lg text-slate-400 hover:bg-slate-800 hover:text-slate-200 text-xs flex items-center gap-1.5 transition"
            title="Upload Photo or Webcam Snapshot"
          >
            <Upload className="w-4 h-4 text-sky-400" />
            <span>Upload/Cam</span>
          </button>

          {/* Generate / Stop Button */}
          {isGenerating ? (
            <button
              onClick={onStop}
              className="px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white text-xs font-bold rounded-lg shadow-md flex items-center gap-2 transition"
              title="Stop generating and keep what has streamed in so far"
            >
              <Square className="w-3.5 h-3.5 fill-current" />
              <span>Stop</span>
            </button>
          ) : (
            <button
              onClick={handleGenerateClick}
              disabled={!canGenerate}
              className="px-4 py-2 bg-gradient-to-r from-indigo-500 to-indigo-600 hover:from-indigo-600 hover:to-indigo-700 text-white text-xs font-bold rounded-lg shadow-md hover:shadow-indigo-500/20 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2 transition"
              title={canGenerate ? 'Generate a component from this sketch' : 'The selected engine is unavailable'}
            >
              <Sparkles className="w-4 h-4" />
              <span>Generate Code</span>
            </button>
          )}
        </div>
      </div>

      {/* Preset Quick Loader Bar */}
      <div className="px-3 py-1.5 bg-slate-950/60 border-b border-slate-800 flex items-center justify-between text-xs text-slate-400">
        <span className="flex items-center gap-1.5 text-slate-400 font-medium">
          <Layers className="w-3.5 h-3.5 text-indigo-400" />
          Presets:
        </span>
        <div className="flex items-center gap-2">
          <button 
            onClick={() => loadPreset('hero')}
            className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white transition"
          >
            SaaS Landing
          </button>
          <button 
            onClick={() => loadPreset('pricing')}
            className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white transition"
          >
            Pricing Matrix
          </button>
          <button 
            onClick={() => loadPreset('login')}
            className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white transition"
          >
            Auth Modal
          </button>
        </div>
      </div>

      {/* Drawing Area */}
      <div className="flex-1 p-4 flex items-center justify-center overflow-auto relative">
        <div className={`relative aspect-square max-h-full max-w-full rounded-xl overflow-hidden shadow-2xl border border-slate-700/60 ${showGrid ? 'bg-[radial-gradient(#e2e8f0_1px,transparent_1px)] [background-size:16px_16px] bg-white' : 'bg-white'}`}>
          <canvas
            ref={canvasRef}
            onMouseDown={startDrawing}
            onMouseMove={draw}
            onMouseUp={stopDrawing}
            onMouseLeave={stopDrawing}
            onTouchStart={startDrawing}
            onTouchMove={draw}
            onTouchEnd={stopDrawing}
            className="w-full h-full cursor-crosshair touch-none"
          />
        </div>
      </div>
    </div>
  );
}
