"""Tests for the OpenRouter / Groq fallback chain.

No real provider is called: the client is pointed at an in-process transport
that speaks the same server-sent-events protocol, and the chain is tested with
stand-in streams.
"""
import asyncio
import contextlib
import json
import unittest
from unittest import mock

import httpx

from app.services import fallback_service
from app.services.fallback_service import (
    Provider,
    configured_providers,
    stream_fallbacks,
    stream_openai_compatible,
)

PROVIDER = Provider("Test", "https://example.test/v1", "secret-key", "vision-model")


def sse(*texts, done=True):
    lines = [": keep-alive", ""]
    for text in texts:
        lines += ["data: " + json.dumps({"choices": [{"delta": {"content": text}}]}), ""]
    if done:
        lines += ["data: [DONE]", ""]
    return "\n".join(lines)


def collect(async_iterable):
    async def run():
        return [chunk async for chunk in async_iterable]

    return asyncio.run(run())


class TestStreamingClient(unittest.TestCase):
    def run_against(self, handler, image=None):
        async def run():
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
                stream = stream_openai_compatible(PROVIDER, "make a page", image, client=client)
                return [chunk async for chunk in stream]

        return asyncio.run(run())

    def test_yields_deltas_and_stops_at_done(self):
        chunks = self.run_against(lambda request: httpx.Response(200, text=sse("<div>", "hi", "</div>")))
        self.assertEqual("".join(chunks), "<div>hi</div>")

    def test_sends_key_model_and_the_sketch_as_an_image(self):
        seen = {}

        def handler(request):
            seen["url"] = str(request.url)
            seen["auth"] = request.headers["authorization"]
            seen["body"] = json.loads(request.content)
            return httpx.Response(200, text=sse("ok"))

        self.run_against(handler, image="data:image/png;base64,AAAA")
        self.assertEqual(seen["url"], "https://example.test/v1/chat/completions")
        self.assertEqual(seen["auth"], "Bearer secret-key")
        self.assertEqual(seen["body"]["model"], "vision-model")
        self.assertTrue(seen["body"]["stream"])
        parts = seen["body"]["messages"][0]["content"]
        self.assertEqual(parts[0], {"type": "text", "text": "make a page"})
        self.assertEqual(parts[1]["image_url"]["url"], "data:image/png;base64,AAAA")

    def test_bare_base64_is_wrapped_as_a_data_url(self):
        seen = {}

        def handler(request):
            seen["body"] = json.loads(request.content)
            return httpx.Response(200, text=sse("ok"))

        self.run_against(handler, image="AAAA")
        url = seen["body"]["messages"][0]["content"][1]["image_url"]["url"]
        self.assertEqual(url, "data:image/png;base64,AAAA")

    def test_an_http_error_raises_with_the_providers_reason(self):
        with self.assertRaises(RuntimeError) as caught:
            self.run_against(lambda request: httpx.Response(401, text='{"error":"bad key"}'))
        self.assertIn("401", str(caught.exception))
        self.assertIn("bad key", str(caught.exception))

    def test_an_error_event_inside_the_stream_raises(self):
        body = 'data: {"error": {"message": "model overloaded"}}\n\n'
        with self.assertRaises(RuntimeError) as caught:
            self.run_against(lambda request: httpx.Response(200, text=body))
        self.assertIn("overloaded", str(caught.exception))


def fake_stream(script):
    """A stand-in for stream_openai_compatible driven by a per-provider script."""
    async def stream(provider, instruction, image, client=None):
        for step in script[provider.name]:
            if isinstance(step, Exception):
                raise step
            yield step

    return stream


class TestFallbackChain(unittest.TestCase):
    def with_keys(self, openrouter="k1", xai="k2"):
        """Set the two keys, and let any sketch be describable in words.

        Groq is sent an outline rather than the image; these tests use a
        placeholder image, so the outline is a placeholder too. A test that
        cares about the outline patches `layout_hint` itself, inside this.
        """
        stack = contextlib.ExitStack()
        stack.enter_context(mock.patch.multiple(
            fallback_service.settings, OPENROUTER_API_KEY=openrouter, GROQ_API_KEY=xai,
            OPENROUTER_MODEL="or-model", GROQ_MODEL="groq-model",
        ))
        stack.enter_context(mock.patch.object(fallback_service, "MIN_PAGE_CHARS", 1))
        stack.enter_context(
            mock.patch.object(fallback_service, "layout_hint", lambda image: " an outline")
        )
        return stack

    def test_providers_without_a_key_are_skipped(self):
        with self.with_keys(openrouter="", xai="k2"):
            self.assertEqual([p.name for p in configured_providers()], ["Groq"])
        with self.with_keys(openrouter="", xai=""):
            self.assertEqual(configured_providers(), [])

    def test_groq_is_tried_before_openrouter(self):
        # Groq answers in seconds; OpenRouter's free models took minutes.
        with self.with_keys():
            self.assertEqual([p.name for p in configured_providers()], ["Groq", "OpenRouter"])

    def test_a_model_setting_can_list_several_models(self):
        with self.with_keys(openrouter=""), mock.patch.object(
            fallback_service.settings, "GROQ_MODEL", "big, small ,"
        ):
            self.assertEqual([p.model for p in configured_providers()], ["big", "small"])

    def test_a_reply_that_is_not_a_page_moves_on_to_the_next_provider(self):
        # OpenRouter's free router once answered a sketch with this.
        script = {"Groq": ["User Safety: safe"], "OpenRouter": ["<div>", "x" * 300, "</div>"]}
        errors = []
        with self.with_keys(), mock.patch.object(
            fallback_service, "MIN_PAGE_CHARS", 200
        ), mock.patch.object(fallback_service, "stream_openai_compatible", fake_stream(script)):
            chunks = collect(stream_fallbacks(errors, image="AAAA"))
        self.assertTrue("".join(chunks).startswith("<div>"))
        self.assertIn("not a page", str(errors[0][1]))
        self.assertNotIn("User Safety", "".join(chunks))

    def test_second_provider_serves_when_the_first_fails(self):
        script = {"Groq": [RuntimeError("HTTP 503")], "OpenRouter": ["<div>", "page", "</div>"]}
        errors = []
        with self.with_keys(), mock.patch.object(
            fallback_service, "stream_openai_compatible", fake_stream(script)
        ):
            chunks = collect(stream_fallbacks(errors, image="AAAA"))
        self.assertEqual("".join(chunks), "<div>page</div>")
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0][0].startswith("Groq"))

    def test_nothing_is_yielded_and_every_failure_recorded_when_all_fail(self):
        script = {"Groq": [RuntimeError("HTTP 503")], "OpenRouter": [RuntimeError("HTTP 401")]}
        errors = []
        with self.with_keys(), mock.patch.object(
            fallback_service, "stream_openai_compatible", fake_stream(script)
        ):
            chunks = collect(stream_fallbacks(errors, image="AAAA"))
        self.assertEqual(chunks, [])
        self.assertEqual([name.split()[0] for name, _ in errors], ["Groq", "OpenRouter"])

    def test_a_failure_mid_stream_does_not_restart_on_the_next_provider(self):
        # Half a page has reached the browser; a second model would begin again.
        script = {"Groq": ["<div>half", RuntimeError("connection lost")], "OpenRouter": ["<div>new"]}
        errors = []
        with self.with_keys(), mock.patch.object(
            fallback_service, "stream_openai_compatible", fake_stream(script)
        ):
            chunks = collect(stream_fallbacks(errors, image="AAAA"))
        self.assertEqual(chunks, ["<div>half"])
        self.assertEqual(len(errors), 1)

    def test_an_empty_response_counts_as_a_failure(self):
        script = {"Groq": [], "OpenRouter": ["<div>ok</div>"]}
        errors = []
        with self.with_keys(), mock.patch.object(
            fallback_service, "stream_openai_compatible", fake_stream(script)
        ):
            chunks = collect(stream_fallbacks(errors, image="AAAA"))
        self.assertEqual(chunks, ["<div>ok</div>"])
        self.assertIn("empty", str(errors[0][1]))

    def test_a_provider_that_cannot_see_gets_the_sketch_described_in_words(self):
        # Groq has no image model: it must receive the detector's outline and
        # no picture, rather than an image it would reject.
        seen = {}

        async def stream(provider, instruction, image, client=None):
            seen[provider.name] = (instruction, image)
            yield "<div>ok</div>"

        outline = " The sketch has been measured. Its structure: 1. navigation bar"
        with self.with_keys(openrouter="", xai="k2"), mock.patch.object(
            fallback_service, "stream_openai_compatible", stream
        ), mock.patch.object(fallback_service, "layout_hint", lambda image: outline):
            collect(stream_fallbacks([], image="AAAA"))
        instruction, image = seen["Groq"]
        self.assertIsNone(image)
        self.assertIn("navigation bar", instruction)

    def test_a_blind_provider_is_skipped_when_the_sketch_cannot_be_described(self):
        errors = []
        with self.with_keys(openrouter="", xai="k2"), mock.patch.object(
            fallback_service, "layout_hint", lambda image: ""
        ):
            chunks = collect(stream_fallbacks(errors, image="AAAA"))
        self.assertEqual(chunks, [])
        self.assertIn("cannot read images", str(errors[0][1]))

    def test_a_provider_that_can_see_is_sent_the_image(self):
        seen = {}

        async def stream(provider, instruction, image, client=None):
            seen[provider.name] = image
            yield "<div>ok</div>"

        with self.with_keys(openrouter="k1", xai=""), mock.patch.object(
            fallback_service, "stream_openai_compatible", stream
        ):
            collect(stream_fallbacks([], image="AAAA"))
        self.assertEqual(seen["OpenRouter"], "AAAA")


if __name__ == "__main__":
    unittest.main()
