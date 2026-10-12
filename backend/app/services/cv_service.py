"""The classical computer-vision engine: no model, no network.

Preprocess, detect, emit. Deterministic and offline, which makes it the
baseline the two language-model engines are measured against.
"""
import asyncio
import logging
from typing import AsyncGenerator, List, Optional

from ..schemas.payload import ChatMessage
from .detect import detect_elements, scene_graph
from .emit import emit_html
from .gemini_service import decode_base64_image
from .ollama_service import render_error_card
from .preprocess import enhance_to_binary

logger = logging.getLogger(__name__)

# Streaming is cosmetic here: the whole document exists in milliseconds, but
# the client renders progressively and the other engines stream, so match them.
CHUNK_LINES = 3
CHUNK_DELAY = 0.01


async def stream_cv(
    image: Optional[str] = None,
    prompt: Optional[str] = None,
    history: Optional[List[ChatMessage]] = None,
    current_code: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """Stream HTML built by the detector rather than by a model."""
    if current_code and not image:
        yield render_error_card(
            title="Refinement Needs an AI Engine",
            message=(
                "The computer-vision engine reads a sketch; it cannot rewrite an "
                "existing component from an instruction. Switch to Gemini or Ollama "
                "to refine, or redraw the change and generate again."
            ),
        )
        return

    if not image:
        yield render_error_card(
            title="No Sketch Provided",
            message="The computer-vision engine needs a drawing or a photo to read.",
        )
        return

    try:
        image_bytes, _ = decode_base64_image(image)
        binary, page_detected = enhance_to_binary(image_bytes)
        roots = detect_elements(binary)
    except Exception as exc:
        logger.exception("Classical pipeline failed")
        yield render_error_card(
            title="Could Not Read the Sketch",
            message=str(exc),
        )
        return

    if not roots:
        yield render_error_card(
            title="No Elements Detected",
            message=(
                "The sketch was read but nothing recognisable was found. Darker, "
                "closed strokes detect best: boxes that join at the corners, and "
                "straight lines for text."
            ),
        )
        return

    logger.info(
        "Classical pipeline: page_detected=%s elements=%s",
        page_detected, scene_graph(binary)["counts"],
    )

    html = emit_html(roots, binary.shape[1])
    lines = html.splitlines(keepends=True)
    for start in range(0, len(lines), CHUNK_LINES):
        yield "".join(lines[start:start + CHUNK_LINES])
        await asyncio.sleep(CHUNK_DELAY)
