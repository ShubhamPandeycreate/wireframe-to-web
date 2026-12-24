import base64
import html
import io
import logging
import re
from typing import AsyncGenerator, List, Optional
from PIL import Image

from ..config import settings
from ..schemas.payload import ChatMessage
from .fallback_service import stream_fallbacks
from .prompts import build_instruction

logger = logging.getLogger(__name__)


def is_model_availability_error(exc: Exception) -> bool:
    """True when the failure is about *this model* rather than the request.

    Only those are worth retrying against another model:
      404             - the model id does not exist
      429             - rate limited; free-tier quotas are per-model
      500/502/503/504 - the model is overloaded or timed out server-side
      client timeouts - the model did not respond in time
    A malformed request (400) or a bad key (401/403) fails identically on every
    candidate, so those stop the loop.
    """
    code = getattr(exc, "code", None)
    if code in (404, 429, 500, 502, 503, 504):
        return True
    if code is not None:
        return False
    # httpx timeouts carry no code and stringify to "", so match on the class.
    if "timeout" in type(exc).__name__.lower():
        return True
    text = str(exc).upper()
    return any(k in text for k in ("NOT_FOUND", "UNAVAILABLE", "RESOURCE_EXHAUSTED",
                                   "DEADLINE_EXCEEDED"))


class StreamCutOff(Exception):
    """A provider failed after part of the page had already been sent."""


def has_gemini_key() -> bool:
    """Whether a usable Gemini key is configured.

    Single source of truth for /api/status and the stream, so the status
    endpoint can never disagree with what generation actually does.
    """
    key = (settings.GEMINI_API_KEY or "").strip()
    return bool(key) and key != "your_gemini_api_key_here"


def decode_base64_image(image_data: str) -> tuple[bytes, str]:
    """Extract raw bytes and mime type from base64 string or data URL."""
    mime_type = "image/png"
    if "base64," in image_data:
        header, base64_str = image_data.split("base64,", 1)
        if "image/jpeg" in header or "image/jpg" in header:
            mime_type = "image/jpeg"
        elif "image/webp" in header:
            mime_type = "image/webp"
    else:
        base64_str = image_data

    image_bytes = base64.b64decode(base64_str, validate=True)
    return image_bytes, mime_type


async def stream_demo_component() -> AsyncGenerator[str, None]:
    """Yield simulated tokens of a sample component when API key is not yet set."""
    import asyncio
    demo_html = """<div class="min-h-screen bg-slate-900 text-white font-sans selection:bg-indigo-500 selection:text-white">
  <!-- Demo Banner Notice -->
  <div class="bg-indigo-600/20 border-b border-indigo-500/30 px-4 py-2 text-center text-xs font-semibold text-indigo-300">
    Demo Mode Active: Add your free GEMINI_API_KEY to backend/.env for live vision generation!
  </div>

  <nav class="flex justify-between items-center px-8 py-5 border-b border-slate-800">
    <div class="flex items-center gap-3">
      <div class="w-9 h-9 rounded-xl bg-indigo-600 flex items-center justify-center font-bold text-white shadow-lg shadow-indigo-500/30">W</div>
      <span class="text-lg font-bold tracking-tight">WireframeAI</span>
    </div>
    <div class="hidden md:flex items-center gap-8 text-sm text-slate-300">
      <a href="#" class="hover:text-white transition">Features</a>
      <a href="#" class="hover:text-white transition">Showcase</a>
      <a href="#" class="hover:text-white transition">Docs</a>
      <button class="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white font-semibold rounded-xl shadow-lg shadow-indigo-600/30 transition">Get Started</button>
    </div>
  </nav>

  <main class="max-w-6xl mx-auto px-6 py-20 flex flex-col items-center text-center">
    <span class="px-3.5 py-1 rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 text-xs font-semibold mb-6">
      Hand-Drawn Sketch to Responsive Tailwind
    </span>
    <h1 class="text-4xl sm:text-6xl font-extrabold tracking-tight max-w-3xl leading-tight">
      Transform Paper Sketches Into <span class="bg-gradient-to-r from-indigo-400 via-sky-400 to-emerald-400 bg-clip-text text-transparent">Living Web Apps</span>
    </h1>
    <p class="text-slate-400 text-base sm:text-lg max-w-2xl mt-6 leading-relaxed">
      Draw on canvas or snap a photo of paper wireframes. Real-time streaming generates modern, fully responsive Tailwind components in seconds.
    </p>
    <div class="flex items-center gap-4 mt-8">
      <button class="px-7 py-3.5 bg-indigo-600 hover:bg-indigo-500 text-white font-semibold rounded-xl shadow-xl shadow-indigo-600/30 transition">Start Prototyping</button>
      <button class="px-7 py-3.5 bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold rounded-xl border border-slate-700 transition">View Components</button>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-6 w-full mt-20 text-left">
      <div class="p-6 rounded-2xl bg-slate-800/60 border border-slate-700/60 hover:border-indigo-500/50 transition">
        <div class="w-10 h-10 rounded-xl bg-indigo-500/10 flex items-center justify-center text-indigo-400 mb-4 font-bold text-lg">⚡</div>
        <h3 class="text-lg font-bold text-white mb-2">Instant SSE Streaming</h3>
        <p class="text-slate-400 text-sm leading-relaxed">Tokens stream directly from the model into the live preview sandbox with zero latency.</p>
      </div>
      <div class="p-6 rounded-2xl bg-slate-800/60 border border-slate-700/60 hover:border-indigo-500/50 transition">
        <div class="w-10 h-10 rounded-xl bg-emerald-500/10 flex items-center justify-center text-emerald-400 mb-4 font-bold text-lg">🛡️</div>
        <h3 class="text-lg font-bold text-white mb-2">Offline GPU Fallback</h3>
        <p class="text-slate-400 text-sm leading-relaxed">Local Ollama Qwen2.5-VL vision model ensures zero-API dependence during offline demos.</p>
      </div>
      <div class="p-6 rounded-2xl bg-slate-800/60 border border-slate-700/60 hover:border-indigo-500/50 transition">
        <div class="w-10 h-10 rounded-xl bg-sky-500/10 flex items-center justify-center text-sky-400 mb-4 font-bold text-lg">💬</div>
        <h3 class="text-lg font-bold text-white mb-2">Conversational Refine</h3>
        <p class="text-slate-400 text-sm leading-relaxed">Iteratively tweak dark mode, buttons, and layout styles using natural language chat.</p>
      </div>
    </div>
  </main>
</div>"""
    words = demo_html.split(" ")
    for i, word in enumerate(words):
        yield word + (" " if i < len(words) - 1 else "")
        await asyncio.sleep(0.015)


async def stream_gemini(
    image: Optional[str] = None,
    prompt: Optional[str] = None,
    history: Optional[List[ChatMessage]] = None,
    current_code: Optional[str] = None
) -> AsyncGenerator[str, None]:
    """Stream HTML code generated by the configured Gemini Flash model."""
    api_key = settings.GEMINI_API_KEY
    request = dict(image=image, prompt=prompt, history=history, current_code=current_code)
    if not has_gemini_key():
        # No Gemini key, but another cloud key may be set: use that before
        # falling back to the canned demo page.
        errors: list = []
        served = False
        async for chunk in stream_fallbacks(errors, **request):
            served = True
            yield chunk
        if served:
            return
        if errors:
            yield _error_card("Generation Error", _describe(errors))
            return
        async for chunk in stream_demo_component():
            yield chunk
        return

    # Use google-genai or google-generativeai
    try:
        from google import genai
        from google.genai import types

        http_options = types.HttpOptions(
            timeout=settings.GEMINI_TIMEOUT_MS,
            retry_options=types.HttpRetryOptions(attempts=1)
        )
        client = genai.Client(api_key=api_key, http_options=http_options)
        contents = []

        if image:
            image_bytes, mime_type = decode_base64_image(image)
            contents.append(
                types.Part.from_bytes(
                    data=image_bytes,
                    mime_type=mime_type
                )
            )

        contents.append(build_instruction(prompt, history, current_code))

        # Configured model first, then a single stable fallback. A longer chain
        # only multiplies the wait before the user sees why nothing generated.
        candidate_models = []
        for m in [settings.GEMINI_MODEL, *settings.GEMINI_FALLBACK_MODEL.split(",")]:
            m = m.strip()
            if m and m not in candidate_models:
                candidate_models.append(m)

        gen_config = types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_level="low")
        )

        errors: list = []
        sent_any = False
        for model_name in candidate_models:
            # Tokens already sent cannot be recalled, so a mid-stream failure
            # rules out retrying: a second model would restart the component
            # and the client would splice two different documents together.
            sent_any = False
            token_buffer: list[str] = []
            buffer_chars = 0
            INITIAL_BUFFER_THRESHOLD = 120
            try:
                response_stream = await client.aio.models.generate_content_stream(
                    model=model_name,
                    contents=contents,
                    config=gen_config,
                )
                async for chunk in response_stream:
                    if chunk.text:
                        if not sent_any:
                            token_buffer.append(chunk.text)
                            buffer_chars += len(chunk.text)
                            if buffer_chars >= INITIAL_BUFFER_THRESHOLD:
                                sent_any = True
                                for b in token_buffer:
                                    yield b
                                token_buffer.clear()
                        else:
                            yield chunk.text

                # Flush any remaining buffer if stream completed under threshold
                if not sent_any and token_buffer:
                    sent_any = True
                    for b in token_buffer:
                        yield b
                    token_buffer.clear()

                return
            except Exception as e_stream:
                logger.exception(
                    "Gemini stream failed (model=%s, mid_stream=%s)", model_name, sent_any
                )
                errors.append((f"Gemini {model_name}", e_stream))
                if sent_any or not is_model_availability_error(e_stream):
                    # Mid-stream, or a failure another model would repeat
                    # (bad key, malformed request): stop here.
                    break

        if sent_any:
            # Part of a page is already on screen. Appending an error card to it
            # would corrupt the markup, so this is reported as an error instead
            # and what arrived is left as it is.
            raise StreamCutOff(f"The response was cut off. {_plain(errors)}")

        # Gemini could not answer and nothing has reached the browser yet, so
        # the other cloud providers get a turn before the user sees an error.
        if not sent_any:
            served = False
            async for chunk in stream_fallbacks(errors, **request):
                served = True
                yield chunk
            if served:
                return

        yield _error_card("Generation Error", _describe(errors))
    except StreamCutOff:
        raise  # the caller turns this into an error banner, not page content
    except Exception as e_genai:
        logger.exception("Gemini client initialisation failed")
        yield _error_card("Initialization Error", html.escape(str(e_genai)))


def _plain(errors: list) -> str:
    """The failures as one line of text, for the error banner."""
    return "; ".join(
        f"{name}: {type(failure).__name__} {str(failure)[:120]}".strip()
        for name, failure in errors
    )


def _describe(errors: list) -> str:
    """Every provider that was tried and why it failed, in the order tried."""
    if not errors:
        return "No provider returned a response."
    lines = []
    for name, failure in errors:
        # httpx timeout exceptions stringify to "", so name the class too.
        detail = f"{type(failure).__name__}: {failure}".rstrip(": ")
        lines.append(f"{name} &mdash; {html.escape(detail[:220])}")
    return "<br>".join(lines)


def _error_card(title: str, message: str) -> str:
    return f"""
        <div class="min-h-screen bg-slate-950 flex items-center justify-center p-6 font-sans">
          <div class="max-w-lg w-full bg-slate-900 border border-rose-500/30 rounded-2xl p-6 shadow-2xl text-center">
            <div class="w-12 h-12 bg-rose-500/10 text-rose-400 rounded-xl flex items-center justify-center mx-auto mb-4 text-xl font-bold">!</div>
            <h3 class="text-base font-bold text-slate-100">{title}</h3>
            <p class="text-xs text-rose-300 mt-2 leading-relaxed text-left">{message}</p>
            <p class="text-[11px] text-slate-500 mt-3">Keys and models are set in backend/.env</p>
          </div>
        </div>
        """
