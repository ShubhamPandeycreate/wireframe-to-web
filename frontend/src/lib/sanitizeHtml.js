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

const BANNER =
  '<img src="https://picsum.photos/seed/workspace/1600/600" alt="Banner photo" ' +
  'class="w-full h-64 object-cover" />';

/**
 * Guarantee the finished page carries a picture.
 *
 * The prompts ask every engine for at least one image, but a prompt is a
 * request, not a guarantee: the local model returned a sign-in form with none.
 * Applied once, when a stream has finished, so a page that is still arriving
 * is not given a banner it is about to supply itself.
 *
 * The banner goes under the navigation if there is one, otherwise at the top
 * of the root element. Error cards are left alone.
 */
export function ensureImage(html) {
  if (!html || /<img\b/i.test(html)) return html;
  if (/bg-(rose|amber)-500\/10/.test(html)) return html; // a rendered error card

  const afterNav = html.match(/<\/(nav|header)>/i);
  if (afterNav) {
    const at = afterNav.index + afterNav[0].length;
    return html.slice(0, at) + '\n' + BANNER + html.slice(at);
  }
  const firstTag = html.match(/^\s*<[a-z][^>]*>/i);
  if (firstTag) {
    return html.slice(0, firstTag[0].length) + '\n' + BANNER + html.slice(firstTag[0].length);
  }
  return BANNER + '\n' + html;
}
