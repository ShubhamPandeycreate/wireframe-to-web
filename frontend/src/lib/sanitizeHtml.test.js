// Run with: npm test   (node's built-in runner, no test dependency)
import test from 'node:test';
import assert from 'node:assert/strict';
import { sanitizeHtmlStream } from './sanitizeHtml.js';

test('passes a bare component through untouched', () => {
  const code = '<div class="p-4"><h1>Hi</h1></div>';
  assert.equal(sanitizeHtmlStream(code), code);
});

test('strips a ```html fence', () => {
  assert.equal(sanitizeHtmlStream('```html\n<div>a</div>\n```'), '<div>a</div>\n');
});

test('unwraps a full document, as the local vision models return', () => {
  const out = sanitizeHtmlStream(
    '<!DOCTYPE html>\n<html lang="en">\n<head><title>x</title></head>\n' +
      '<body class="bg-slate-50">\n<nav>nav</nav>\n</body>\n</html>'
  );
  for (const tag of ['<!DOCTYPE', '<html', '<head', '<body']) {
    assert.ok(!out.includes(tag), `${tag} should be gone, got: ${out}`);
  }
  assert.ok(out.includes('<nav>nav</nav>'));
});

test('keeps <header> and <body>-prefixed class names', () => {
  const code = '<header class="bodyguard">h</header>';
  assert.equal(sanitizeHtmlStream(code), code);
});

test('is safe on a partial stream', () => {
  assert.equal(sanitizeHtmlStream('<div class="min-h-'), '<div class="min-h-');
  assert.equal(sanitizeHtmlStream(''), '');
  assert.equal(sanitizeHtmlStream(undefined), '');
});
