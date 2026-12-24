import React from 'react';
import { X, BookOpen, Layers, Image as ImageIcon, MousePointerClick, AlignLeft, Grid, UserCircle2, TextCursorInput } from 'lucide-react';

export default function LegendModal({ isOpen, onClose }) {
  if (!isOpen) return null;

  const symbols = [
    {
      icon: <Layers className="w-5 h-5 text-indigo-400" />,
      symbol: 'Top Horizontal Bar',
      semantic: 'Navigation Header',
      output: '<nav class="flex justify-between items-center px-6 py-4 border-b"> with brand logo and links'
    },
    {
      icon: <ImageIcon className="w-5 h-5 text-sky-400" />,
      symbol: 'Rectangle with internal "X"',
      semantic: 'Image Container',
      output: 'Responsive <img> with a seeded Picsum photo (picsum.photos) or placeholder container'
    },
    {
      icon: <MousePointerClick className="w-5 h-5 text-emerald-400" />,
      symbol: 'Rounded Box + Text',
      semantic: 'Action Button',
      output: '<button class="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition">'
    },
    {
      icon: <AlignLeft className="w-5 h-5 text-amber-400" />,
      symbol: 'Parallel Lines',
      semantic: 'Typography & Copy',
      output: 'Realistic semantic <h1>, <h2>, or <p> tags with context-aware readable text'
    },
    {
      icon: <Grid className="w-5 h-5 text-purple-400" />,
      symbol: 'Side-by-Side Boxes',
      semantic: 'Card Grid',
      output: 'Responsive container: <div class="grid grid-cols-1 md:grid-cols-3 gap-6">'
    },
    {
      icon: <TextCursorInput className="w-5 h-5 text-pink-400" />,
      symbol: 'Labeled Rectangles',
      semantic: 'Form Fields',
      output: 'Styled <label> and <input class="border rounded-md px-3 py-2 focus:ring-2">'
    },
    {
      icon: <UserCircle2 className="w-5 h-5 text-teal-400" />,
      symbol: 'Small Circle',
      semantic: 'Avatar / Badge',
      output: '<img class="w-10 h-10 rounded-full"> or status pill badge'
    }
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-2xl overflow-hidden shadow-2xl flex flex-col max-h-[85vh]">
        {/* Header */}
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="p-2 bg-emerald-600/20 text-emerald-400 rounded-lg">
              <BookOpen className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-100">Wireframe Shorthand Notation Guide</h3>
              <p className="text-[11px] text-slate-400">Supported visual patterns recognized by the AI vision pipeline</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-4 overflow-y-auto divide-y divide-slate-800/60">
          {symbols.map((item, idx) => (
            <div key={idx} className="py-3 flex items-start gap-4">
              <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800 shrink-0">
                {item.icon}
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <h4 className="text-xs font-bold text-slate-200">{item.symbol}</h4>
                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-slate-800 text-indigo-300">
                    {item.semantic}
                  </span>
                </div>
                <p className="text-[11px] font-mono text-slate-400 mt-1 bg-slate-950/60 p-2 rounded-lg border border-slate-800/40">
                  {item.output}
                </p>
              </div>
            </div>
          ))}
        </div>

        {/* Footer */}
        <div className="p-3 border-t border-slate-800 bg-slate-950/50 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold rounded-xl transition"
          >
            Got it
          </button>
        </div>
      </div>
    </div>
  );
}
