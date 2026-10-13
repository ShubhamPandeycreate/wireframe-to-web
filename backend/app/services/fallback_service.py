"""Cloud providers tried when Gemini cannot answer: OpenRouter, then Grok.

Both speak the OpenAI chat-completions protocol, so one streaming client
serves both and adding a third is a line in `configured_providers`.

A provider is only used if its key is set, and only if nothing has been sent
to the browser yet: tokens cannot be recalled, and a second model would start
the page again from the top.
"""
import json
import logging
from dataclasses import dataclass
from typing import AsyncGenerator, List, Optional

import httpx

from ..config import settings
from ..schemas.payload import ChatMessage
from .prompts import build_instruction

logger = logging.getLogger(__name__)


@dataclass
class Provider:
    name: str
    base_url: str
    api_key: str
    model: str


def configured_providers() -> List[Provider]:
    """Fallback providers that have a key, in the order they are tried."""
    candidates = [
        Provider("OpenRouter", "https://openrouter.ai/api/v1",
                 settings.OPENROUTER_API_KEY, settings.OPENROUTER_MODEL),
        Provider("Grok", "https://api.x.ai/v1",
                 settings.XAI_API_KEY, settings.XAI_MODEL),
    ]
    return [p for p in candidates if (p.api_key or "").strip()]


def _as_data_url(image: str) -> str:
    return image if image.startswith("data:") else f"data:image/png;base64,{image}"


async def stream_openai_compatible(
    provider: Provider,
    instruction: str,
    image: Optional[str],
    client: Optional[httpx.AsyncClient] = None,
) -> AsyncGenerator[str, None]:
    """Stream text from one provider. Raises on any failure."""
    content = [{"type": "text", "text": instruction}]
    if image:
        content.append({"type": "image_url", "image_url": {"url": _as_data_url(image)}})

    request = {
        "model": provider.model,
        "stream": True,
        "messages": [{"role": "user", "content": content}],
    }
    headers = {"Authorization": f"Bearer {provider.api_key}"}
    timeout = settings.GEMINI_TIMEOUT_MS / 1000

    owns_client = client is None
    client = client or httpx.AsyncClient(timeout=timeout)
    try:
        async with client.stream(
            "POST", f"{provider.base_url}/chat/completions", json=request, headers=headers
        ) as response:
            if response.status_code != 200:
                body = (await response.aread()).decode("utf-8", errors="ignore")
                raise RuntimeError(f"HTTP {response.status_code}: {body[:300]}")

            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue  # blank separators and ": keep-alive" comments
                data = line[5:].strip()
                if data == "[DONE]":
                    return
                try:
                    event = json.loads(data)
                except json.JSONDecodeError:
                    continue
                if event.get("error"):
                    raise RuntimeError(str(event["error"])[:300])
                for choice in event.get("choices") or []:
                    text = (choice.get("delta") or {}).get("content")
                    if text:
                        yield text
    finally:
        if owns_client:
            await client.aclose()


async def stream_fallbacks(
    errors: list,
    image: Optional[str] = None,
    prompt: Optional[str] = None,
    history: Optional[List[ChatMessage]] = None,
    current_code: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """Try each configured provider until one produces output.

    Yields nothing if none succeeds; each failure is appended to `errors` as
    (provider name, exception) so the caller can report what was tried.
    """
    instruction = build_instruction(prompt, history, current_code)
    for provider in configured_providers():
        sent_any = False
        try:
            async for chunk in stream_openai_compatible(provider, instruction, image):
                sent_any = True
                yield chunk
            if sent_any:
                logger.info("Served by fallback provider %s (%s)", provider.name, provider.model)
                return
            raise RuntimeError("the provider returned an empty response")
        except Exception as exc:
            logger.exception("%s failed (model=%s, mid_stream=%s)",
                             provider.name, provider.model, sent_any)
            errors.append((f"{provider.name} {provider.model}", exc))
            if sent_any:
                return  # half a page is out; another provider would restart it
