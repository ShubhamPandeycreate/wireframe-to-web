import { useState, useCallback, useRef } from 'react';

export function useGenerator() {
  const [code, setCode] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState(null);
  const [history, setHistory] = useState([]);
  const [selectedEngine, setSelectedEngine] = useState('gemini'); // 'gemini' | 'ollama'
  
  const abortControllerRef = useRef(null);

  /**
   * Helper to clean LLM markdown fences on the fly
   */
  const sanitizeHtmlStream = (rawText) => {
    let cleaned = rawText;
    // Remove leading ```html or ```
    cleaned = cleaned.replace(/^```(?:html)?\s*\n?/i, '');
    // Remove trailing ```
    cleaned = cleaned.replace(/```\s*$/i, '');
    return cleaned;
  };

  /**
   * Core SSE Streaming Handler
   */
  const streamFromBackend = useCallback(async (payload) => {
    // Abort any existing stream
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    const controller = new AbortController();
    abortControllerRef.current = controller;

    setIsStreaming(true);
    setError(null);
    setCode('');

    let accumulatedCode = '';
    // Tracked locally, not in state: `error` read from this closure would be
    // frozen at its initial value (the callback has an empty dependency list),
    // and a setError() a few lines above is not visible here in any case.
    let sawError = false;

    try {
      const response = await fetch('/api/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
        signal: controller.signal,
      });

      if (!response.ok) {
        const errJson = await response.json().catch(() => ({}));
        throw new Error(errJson.detail || `Server error: HTTP ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';

      let streamCompleted = false;
      while (!streamCompleted) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          const trimmed = line.trim();
          if (!trimmed || !trimmed.startsWith('data: ')) continue;

          const dataContent = trimmed.slice(6);
          if (dataContent === '[DONE]') {
            streamCompleted = true;
            setIsStreaming(false);
            reader.cancel().catch(() => {});
            break;
          }

          try {
            const parsed = JSON.parse(dataContent);
            if (parsed.error) {
              sawError = true;
              setError(parsed.error);
            } else if (parsed.token) {
              accumulatedCode += parsed.token;
              setCode(sanitizeHtmlStream(accumulatedCode));
            }
          } catch (e) {
            // Raw text fallback
            accumulatedCode += dataContent;
            setCode(sanitizeHtmlStream(accumulatedCode));
          }
        }
      }

      const finalCode = sanitizeHtmlStream(accumulatedCode);
      if (finalCode && finalCode.trim()) {
        setCode(finalCode);
      } else if (!sawError) {
        setError('Generation completed without code output. Please verify prompt or try the other engine.');
      }
      return finalCode;
    } catch (err) {
      if (err.name !== 'AbortError') {
        console.error('Generation failed:', err);
        setError(err.message || 'Failed to stream response from backend.');
      }
    } finally {
      setIsStreaming(false);
    }
  }, []);

  /**
   * Generate initial component from Sketch/Photo
   */
  const generateFromSketch = useCallback(async (imageBase64, prompt = '') => {
    const payload = {
      image: imageBase64,
      prompt: prompt,
      history: [],
      current_code: null,
      engine: selectedEngine,
    };

    const generated = await streamFromBackend(payload);
    if (generated) {
      setHistory([
        { role: 'user', content: prompt ? `Wireframe Sketch with note: ${prompt}` : 'Initial Wireframe Sketch' },
        { role: 'assistant', content: generated },
      ]);
    }
  }, [selectedEngine, streamFromBackend]);

  /**
   * Refine existing component via natural language
   */
  const refineCode = useCallback(async (refinementPrompt) => {
    if (!code) return;

    const newHistory = [
      ...history,
      { role: 'user', content: refinementPrompt },
    ];

    const payload = {
      image: null,
      prompt: refinementPrompt,
      history: newHistory,
      current_code: code,
      engine: selectedEngine,
    };

    const updated = await streamFromBackend(payload);
    if (updated) {
      setHistory([
        ...newHistory,
        { role: 'assistant', content: updated },
      ]);
    }
  }, [code, history, selectedEngine, streamFromBackend]);

  const stopGeneration = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      setIsStreaming(false);
    }
  }, []);

  return {
    code,
    setCode,
    isStreaming,
    error,
    history,
    selectedEngine,
    setSelectedEngine,
    generateFromSketch,
    refineCode,
    stopGeneration,
  };
}
