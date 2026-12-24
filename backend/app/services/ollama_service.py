import base64
import html
import json
import logging
import re
from typing import AsyncGenerator, List, Optional, Tuple
import httpx

from ..config import settings
from ..schemas.payload import ChatMessage
from .prompts import WIREFRAME_SYSTEM_PROMPT, REFINEMENT_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


def extract_html_markup(text: str) -> str:
    """Extract HTML code component from raw text or thinking output."""
    if not text:
        return ""
    # 1. Match code fences ```html ... ``` - grab the last valid block
    fenced = re.findall(r"```(?:html)?\s*(<[\s\S]*?>[\s\S]*?)(?:```|$)", text, re.IGNORECASE)
    if fenced:
        for match in reversed(fenced):
            cleaned = match.strip()
            if cleaned.startswith("<") and ("</" in cleaned or cleaned.endswith(">")):
                return cleaned

    # 2. Match full HTML documents: <!DOCTYPE html> ... </html> or <html ... </html>
    doc_match = re.search(r"(<!DOCTYPE html[\s\S]*?</html>|<html[\s\S]*?</html>)", text, re.IGNORECASE)
    if doc_match:
        return doc_match.group(1).strip()

    # 3. Match container tag pairs: <div ... </div> or <section ... </section>
    containers = re.findall(r"(<(?:div|section|nav|header|main|aside|footer|body)[\s>][\s\S]*?</(?:div|section|nav|header|main|aside|footer|body)>)", text, re.IGNORECASE)
    if containers:
        longest = max(containers, key=len)
        if len(longest) > 40:
            return longest.strip()

    return ""


def sanitize_base64_for_ollama(image_data: str) -> str:
    """Extract raw base64 string without data URI prefix."""
    if "base64," in image_data:
        return image_data.split("base64,", 1)[1]
    return image_data


async def check_ollama_status() -> Tuple[bool, List[str]]:
    """Check if local Ollama daemon is reachable and list available models."""
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", [])]
                return True, models
    except Exception:
        logger.debug("Ollama status check failed", exc_info=True)
    return False, []


def render_error_card(title: str, message: str, action_command: str = "") -> str:
    """Return a styled Tailwind warning card instead of a silent HTML comment."""
    safe_title = html.escape(title)
    safe_message = html.escape(message)
    safe_command = html.escape(action_command)
    cmd_block = f"""
    <div class="mt-4 p-3 bg-slate-950 border border-slate-800 rounded-lg text-left">
      <div class="text-[11px] text-slate-400 font-sans mb-1 font-medium">Run this in terminal:</div>
      <code class="text-xs font-mono text-emerald-400 font-semibold selection:bg-emerald-500 selection:text-black">{safe_command}</code>
    </div>
    """ if action_command else ""

    return f"""
    <div class="min-h-screen bg-slate-950 flex items-center justify-center p-6 font-sans">
      <div class="max-w-md w-full bg-slate-900 border border-amber-500/30 rounded-2xl p-6 shadow-2xl text-center">
        <div class="w-12 h-12 bg-amber-500/10 text-amber-400 rounded-xl flex items-center justify-center mx-auto mb-4 text-2xl font-bold">
          !
        </div>
        <h3 class="text-base font-bold text-slate-100">{safe_title}</h3>
        <p class="text-xs text-slate-400 mt-2 leading-relaxed">{safe_message}</p>
        {cmd_block}
      </div>
    </div>
    """


# Whether to give the model the classical detector's reading of the sketch.
USE_LAYOUT_HINT = True


def layout_hint(image: Optional[str]) -> str:
    """The detected layout as text, to go with the image; "" if there is none.

    A 7B vision model reads small structure poorly: it turned a sign-in form
    into two buttons and a pricing table into picture cards. The detector has
    already measured the layout, so the model is told what it is looking at and
    left to do what it is good at, which is writing the page.
    """
    if not image:
        return ""
    try:
        # Imported here: these pull in OpenCV, which this service otherwise
        # does not need.
        from .detect import detect_elements
        from .emit import describe_layout
        from .gemini_service import decode_base64_image
        from .preprocess import enhance_to_binary

        image_bytes, _ = decode_base64_image(image)
        binary, _ = enhance_to_binary(image_bytes)
        outline = describe_layout(detect_elements(binary))
    except Exception:
        # Not a line drawing, or unreadable: the model works from the image alone.
        logger.info("No layout hint for this image", exc_info=True)
        return ""
    if not outline:
        return ""
    return (
        "\n\nThe sketch has been measured. Its structure, top to bottom, is:\n" + outline
        + "\n\nBuild that structure in that order. It is the skeleton, not the whole "
        "page: every other rule still applies, so write full realistic copy, include at "
        "least one <img> from picsum.photos, and end with a <footer>."
    )


async def stream_ollama(
    image: Optional[str] = None,
    prompt: Optional[str] = None,
    history: Optional[List[ChatMessage]] = None,
    current_code: Optional[str] = None
) -> AsyncGenerator[str, None]:
    """Stream HTML code generated by local Ollama vision model."""
    is_online, models = await check_ollama_status()
    if not is_online:
        yield render_error_card(
            title="Ollama is Not Running",
            message="The local Ollama server is not reachable on port 11434.",
            action_command="ollama serve"
        )
        return

    # Configured model first; the qwen2.5-VL preference below is the fallback
    # for when it is not pulled, not an override of an explicit setting.
    target_model = settings.OLLAMA_MODEL
    if not any(target_model in m for m in models):
        # qwen2.5-VL is the best non-reasoning vision model to fall back to.
        qwen25_models = [
            m for m in models
            if "qwen2.5" in m.lower() and ("vl" in m.lower() or "vision" in m.lower())
        ]
        vision_candidates = qwen25_models or [
            m for m in models
            if any(k in m.lower() for k in ["vl", "vision", "moondream", "llava"])
        ]
        if not vision_candidates:
            yield render_error_card(
                title="Vision Model Missing in Ollama",
                message=f"Model '{settings.OLLAMA_MODEL}' was not found in Ollama. For a 6GB VRAM consumer GPU, we recommend pulling 'qwen2.5vl:3b'.",
                action_command="ollama pull qwen2.5vl:3b"
            )
            return
        target_model = vision_candidates[0]
        logger.info(
            "Configured model %s is not pulled; using %s",
            settings.OLLAMA_MODEL, target_model,
        )

    ollama_url = f"{settings.OLLAMA_BASE_URL}/api/chat"

    messages = []
    if current_code:
        sys_prompt = f"{REFINEMENT_SYSTEM_PROMPT}\n\nExisting HTML Code:\n```html\n{current_code}\n```"
        user_content = prompt or "Update and refine the component based on the request."
    else:
        # The same notation guide the cloud model gets. A one-line instruction
        # was used here before, which never told the local model what the
        # symbols mean: it produced a 3-column grid in 0 of 4 runs on the sample
        # sketch, against 3 of 4 with this.
        sys_prompt = WIREFRAME_SYSTEM_PROMPT
        user_content = prompt or "Convert this wireframe sketch into a complete responsive Tailwind CSS component."
        if USE_LAYOUT_HINT:
            user_content += layout_hint(image)

    messages.append({"role": "system", "content": sys_prompt})
    if history:
        for msg in history:
            messages.append({"role": msg.role, "content": msg.content})

    user_msg = {"role": "user", "content": user_content}
    if image:
        user_msg["images"] = [sanitize_base64_for_ollama(image)]
    messages.append(user_msg)

    # Reasoning models (like qwen3-vl, deepseek-r1) spend their generation tokens
    # in an extensive chain-of-thought (<think>...</think>) before emitting content,
    # causing frontend/client streaming timeouts and token exhaustion.
    # Prefilling an empty thinking block prompts the engine to begin generating
    # the target HTML component immediately into the content stream.
    is_reasoning_model = any(
        k in target_model.lower() for k in ["qwen3", "r1", "reasoning"]
    )
    if is_reasoning_model:
        messages.append({"role": "assistant", "content": "<think>\n</think>\n"})

    payload = {
        "model": target_model,
        "messages": messages,
        "stream": True,
        "options": {
            "num_ctx": 8192,
            "temperature": 0.2,
            # Off. HTML is repetition by nature, and a penalty on it made the
            # layout differ run to run and discouraged refinement from
            # reproducing the code it was asked to edit.
            "repeat_penalty": 1.0,
            "num_predict": 4096,
        }
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream("POST", ollama_url, json=payload) as response:
                if response.status_code != 200:
                    err_text = await response.aread()
                    logger.error(
                        "Ollama returned HTTP %s (model=%s): %s",
                        response.status_code, target_model,
                        err_text.decode("utf-8", errors="ignore")[:500],
                    )
                    yield render_error_card(
                        title=f"Ollama Returned HTTP {response.status_code}",
                        message=f"Error from Ollama: {err_text.decode('utf-8', errors='ignore')}"
                    )
                    return

                accumulated_tokens = []
                accumulated_thinking = []

                async for line in response.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        chunk = json.loads(line)
                        msg = chunk.get("message", {})
                        token = msg.get("content", "") or chunk.get("response", "")
                        th = msg.get("thinking", "") or chunk.get("thinking", "")
                        if th:
                            accumulated_thinking.append(th)
                        if token:
                            accumulated_tokens.append(token)
                            yield token
                        if chunk.get("done", False):
                            break
                    except json.JSONDecodeError:
                        continue

                # If model spent its tokens in thinking without emitting content tokens
                if not accumulated_tokens and accumulated_thinking:
                    full_th = "".join(accumulated_thinking)
                    extracted = extract_html_markup(full_th)
                    if extracted:
                        yield extracted
                    else:
                        yield render_error_card(
                            title="No Component Generated",
                            message="The local vision model processed the wireframe but did not output HTML. Pulling 'qwen2.5vl:3b' is recommended for local inference."
                        )
    except Exception as e:
        logger.exception("Ollama stream failed (model=%s)", target_model)
        yield render_error_card(
            title="Ollama Stream Failed",
            message=str(e),
            action_command="ollama serve"
        )
