"""Cloud providers tried when Gemini cannot answer: Groq, then OpenRouter.

Both speak the OpenAI chat-completions protocol, so one streaming client
serves both and adding a third is a line in `configured_providers`.

OpenRouter is given the sketch. Groq serves no model that reads images, so it
is given the classical detector's description of the sketch in words instead:
the vision is done locally and the model only has to write the page.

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
from .ollama_service import layout_hint
from .prompts import build_instruction

logger = logging.getLogger(__name__)


@dataclass
class Provider:
    name: str
    base_url: str
    api_key: str
    model: str
    vision: bool = True     # False: send a text outline of the sketch, not the image


# A reply shorter than this, or with no markup in it, is not a page. OpenRouter's
# free router once handed a sketch to a content-safety classifier, which
# answered "User Safety: safe"; that has to count as a failure, not as output.
MIN_PAGE_CHARS = 200


def configured_providers() -> List[Provider]:
    """Fallback providers that have a key, in the order they are tried.

    Groq comes first because it answers in seconds and does so reliably;
    OpenRouter's free models read the sketch itself but took minutes when they
    answered at all. Each `*_MODEL` setting may list several models, tried in
    turn, since free limits are per model.
    """
    sources = [
        ("Groq", "https://api.groq.com/openai/v1",
         settings.GROQ_API_KEY, settings.GROQ_MODEL, False),
        ("OpenRouter", "https://openrouter.ai/api/v1",
         settings.OPENROUTER_API_KEY, settings.OPENROUTER_MODEL, True),
    ]
    providers = []
    for name, base_url, key, models, vision in sources:
        if not (key or "").strip():
            continue
        for model in models.split(","):
            if model.strip():
                providers.append(Provider(name, base_url, key, model.strip(), vision))
    return providers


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
            text, picture = instruction, image
            if image and not provider.vision:
                outline = layout_hint(image)
                if not outline:
                    raise RuntimeError(
                        "this provider cannot read images, and the sketch could not "
                        "be described in words for it"
                    )
                text, picture = instruction + outline, None
            # Hold the opening back until it is plainly a page. Once anything
            # is sent it cannot be recalled, and the next provider is only an
            # option while nothing has been.
            held = ""
            async for chunk in stream_openai_compatible(provider, text, picture):
                if sent_any:
                    yield chunk
                    continue
                held += chunk
                if len(held) >= MIN_PAGE_CHARS and "<" in held:
                    sent_any = True
                    yield held
            if sent_any:
                logger.info("Served by fallback provider %s (%s)", provider.name, provider.model)
                return
            if not held.strip():
                raise RuntimeError("the provider returned an empty response")
            raise RuntimeError(f"the reply was not a page: {held.strip()[:80]!r}")
        except Exception as exc:
            logger.exception("%s failed (model=%s, mid_stream=%s)",
                             provider.name, provider.model, sent_any)
            errors.append((f"{provider.name} {provider.model}", exc))
            if sent_any:
                return  # half a page is out; another provider would restart it
