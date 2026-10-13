// Run with: npm test   (node's built-in runner, no test dependency)
import test from 'node:test';
import assert from 'node:assert/strict';
import { ensureImage, sanitizeHtmlStream } from './sanitizeHtml.js';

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


test('a page that already has an image is left alone', () => {
  const html = '<div><img src="x.png" alt=""><p>hi</p></div>';
  assert.equal(ensureImage(html), html);
});

test('a page with no image gets a banner under its navigation', () => {
  const out = ensureImage('<div><nav>links</nav><main>form</main></div>');
  assert.equal((out.match(/<img\b/g) || []).length, 1);
  assert.ok(out.indexOf('</nav>') < out.indexOf('<img'), 'banner should follow the nav');
  assert.ok(out.indexOf('<img') < out.indexOf('<main>'), 'banner should precede the content');
});

test('with no navigation the banner goes at the top of the root element', () => {
  const out = ensureImage('<div class="p-4"><form>fields</form></div>');
  assert.ok(out.startsWith('<div class="p-4">\n<img'));
  assert.ok(out.endsWith('</div>'), 'the root element still closes the page');
});

test('an error card is not decorated with a banner', () => {
  const card = '<div><div class="bg-rose-500/10">!</div><h3>Generation Error</h3></div>';
  assert.equal(ensureImage(card), card);
});

test('the banner uses an address that always resolves', () => {
  assert.match(ensureImage('<div></div>'), /https:\/\/picsum\.photos\/seed\/\w+\/\d+\/\d+/);
});
