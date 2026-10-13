"""Tests for the OpenRouter / Grok fallback chain.

No real provider is called: the client is pointed at an in-process transport
that speaks the same server-sent-events protocol, and the chain is tested with
stand-in streams.
"""
import asyncio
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
        return mock.patch.multiple(
            fallback_service.settings, OPENROUTER_API_KEY=openrouter, XAI_API_KEY=xai
        )

    def test_providers_without_a_key_are_skipped(self):
        with self.with_keys(openrouter="", xai="k2"):
            self.assertEqual([p.name for p in configured_providers()], ["Grok"])
        with self.with_keys(openrouter="", xai=""):
            self.assertEqual(configured_providers(), [])

    def test_openrouter_is_tried_before_grok(self):
        with self.with_keys():
            self.assertEqual([p.name for p in configured_providers()], ["OpenRouter", "Grok"])

    def test_second_provider_serves_when_the_first_fails(self):
        script = {"OpenRouter": [RuntimeError("HTTP 503")], "Grok": ["<div>", "page", "</div>"]}
        errors = []
        with self.with_keys(), mock.patch.object(
            fallback_service, "stream_openai_compatible", fake_stream(script)
        ):
            chunks = collect(stream_fallbacks(errors, image="AAAA"))
        self.assertEqual("".join(chunks), "<div>page</div>")
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0][0].startswith("OpenRouter"))

    def test_nothing_is_yielded_and_every_failure_recorded_when_all_fail(self):
        script = {"OpenRouter": [RuntimeError("HTTP 503")], "Grok": [RuntimeError("HTTP 401")]}
        errors = []
        with self.with_keys(), mock.patch.object(
            fallback_service, "stream_openai_compatible", fake_stream(script)
        ):
            chunks = collect(stream_fallbacks(errors, image="AAAA"))
        self.assertEqual(chunks, [])
        self.assertEqual([name.split()[0] for name, _ in errors], ["OpenRouter", "Grok"])

    def test_a_failure_mid_stream_does_not_restart_on_the_next_provider(self):
        # Half a page has reached the browser; a second model would begin again.
        script = {"OpenRouter": ["<div>half", RuntimeError("connection lost")], "Grok": ["<div>new"]}
        errors = []
        with self.with_keys(), mock.patch.object(
            fallback_service, "stream_openai_compatible", fake_stream(script)
        ):
            chunks = collect(stream_fallbacks(errors, image="AAAA"))
        self.assertEqual(chunks, ["<div>half"])
        self.assertEqual(len(errors), 1)

    def test_an_empty_response_counts_as_a_failure(self):
        script = {"OpenRouter": [], "Grok": ["<div>ok</div>"]}
        errors = []
        with self.with_keys(), mock.patch.object(
            fallback_service, "stream_openai_compatible", fake_stream(script)
        ):
            chunks = collect(stream_fallbacks(errors, image="AAAA"))
        self.assertEqual(chunks, ["<div>ok</div>"])
        self.assertIn("empty", str(errors[0][1]))


if __name__ == "__main__":
    unittest.main()
