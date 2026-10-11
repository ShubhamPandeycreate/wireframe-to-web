"""Run with: .venv\\Scripts\\python.exe -m unittest discover -s tests

Covers the two pieces of non-obvious logic in the services: deciding which
Gemini failures are worth retrying on another model, and digging HTML out of a
local model's thinking output.
"""
import unittest

from app.services.gemini_service import is_model_availability_error
from app.services.ollama_service import extract_html_markup


class _ApiError(Exception):
    def __init__(self, code):
        super().__init__(f"HTTP {code}")
        self.code = code


class TestModelAvailabilityError(unittest.TestCase):
    def test_retries_when_the_model_itself_is_the_problem(self):
        # 404 wrong id, 429 per-model rate limit, 5xx overloaded or timed out
        for code in (404, 429, 500, 502, 503, 504):
            self.assertTrue(is_model_availability_error(_ApiError(code)), code)

    def test_stops_on_failures_another_model_would_repeat(self):
        for code in (400, 401, 403):
            self.assertFalse(is_model_availability_error(_ApiError(code)), code)

    def test_retries_on_a_client_timeout(self):
        # httpx timeouts carry no code and str() to "", hence the class check
        class ReadTimeout(Exception):
            pass

        self.assertTrue(is_model_availability_error(ReadTimeout()))

    def test_stops_on_an_unrelated_error(self):
        self.assertFalse(is_model_availability_error(ValueError("boom")))


class TestExtractHtmlMarkup(unittest.TestCase):
    def test_pulls_markup_out_of_a_fenced_block(self):
        text = 'Sure!\n```html\n<div class="p-4">hi</div>\n```\nHope that helps.'
        self.assertEqual(extract_html_markup(text), '<div class="p-4">hi</div>')

    def test_finds_a_bare_container_with_no_fence(self):
        text = "I will build this: <section class='grid'>cards go here</section> done."
        self.assertIn("<section", extract_html_markup(text))

    def test_returns_empty_when_there_is_no_markup(self):
        self.assertEqual(extract_html_markup("I was unable to read the sketch."), "")
        self.assertEqual(extract_html_markup(""), "")


if __name__ == "__main__":
    unittest.main()
