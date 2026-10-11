/**
 * Normalise a model's streamed output into a bare component.
 *
 * Both engines are told to return only the inner container, but models drift:
 * Gemini sometimes wraps the markup in a ```html fence, and the local vision
 * models routinely return a whole <!DOCTYPE html> page. Either shape nests a
 * second document inside the preview and export shells, which produces an
 * invalid file from the Download button.
 *
 * Safe to call on a partial stream: it is only ever removing wrapper markup.
 *
 * shortcut: a <head> block is only removed once its closing tag has streamed
 * in, so its text can flash in the preview mid-stream. Revisit if that shows.
 */
export function sanitizeHtmlStream(rawText) {
  if (!rawText) return '';
  return rawText
    .replace(/^```(?:html)?\s*\n?/i, '')
    .replace(/```\s*$/i, '')
    .replace(/<!DOCTYPE[^>]*>/gi, '')
    .replace(/<head\b[\s\S]*?<\/head>/gi, '')
    .replace(/<\/?html\b[^>]*>/gi, '')
    .replace(/<\/?body\b[^>]*>/gi, '')
    .trimStart();
}
