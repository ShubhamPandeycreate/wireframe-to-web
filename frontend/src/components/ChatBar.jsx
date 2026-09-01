import React, { useState } from 'react';
import { Send, Sparkles, MessageSquare } from 'lucide-react';

export default function ChatBar({ onRefine, isGenerating, disabled }) {
  const [prompt, setPrompt] = useState('');

  const quickChips = [
    'Switch to dark slate theme',
    'Make main CTA button emerald green',
    'Add rounded-2xl modern corners',
    'Add an email newsletter footer',
    'Use minimalist typography'
  ];

  const handleSubmit = (e) => {
    e?.preventDefault();
    if (!prompt.trim() || isGenerating || disabled) return;
    onRefine(prompt.trim());
    setPrompt('');
  };

  const handleChipClick = (chipText) => {
    if (isGenerating || disabled) return;
    onRefine(chipText);
  };

  return (
    <div className="p-3 bg-slate-900 border-t border-slate-800 flex flex-col gap-2">
      {/* Quick Action Chips */}
      <div className="flex items-center gap-1.5 overflow-x-auto pb-1 text-xs">
        <span className="text-[11px] font-semibold text-slate-500 flex items-center gap-1 whitespace-nowrap">
          <Sparkles className="w-3 h-3 text-indigo-400" />
          Quick Refine:
        </span>
        {quickChips.map((chip, idx) => (
          <button
            key={idx}
            onClick={() => handleChipClick(chip)}
            disabled={disabled || isGenerating}
            className="px-2.5 py-1 rounded-full bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-300 hover:text-white text-[11px] whitespace-nowrap border border-slate-700/60 transition"
          >
            {chip}
          </button>
        ))}
      </div>

      {/* Input Form */}
      <form onSubmit={handleSubmit} className="flex items-center gap-2">
        <div className="relative flex-1">
          <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-500">
            <MessageSquare className="w-4 h-4" />
          </div>
          <input
            type="text"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            disabled={disabled || isGenerating}
            placeholder={
              disabled
                ? 'Generate a component first to enable iterative refinement...'
                : 'Ask AI to modify design (e.g. "Add a hero badge and make navbar sticky")...'
            }
            className="w-full pl-9 pr-4 py-2 bg-slate-950 border border-slate-800 rounded-xl text-xs text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 disabled:opacity-50 transition"
          />
        </div>

        <button
          type="submit"
          disabled={!prompt.trim() || disabled || isGenerating}
          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white text-xs font-bold rounded-xl flex items-center gap-1.5 transition shadow-sm"
        >
          <Send className="w-3.5 h-3.5" />
          <span>Refine</span>
        </button>
      </form>
    </div>
  );
}
