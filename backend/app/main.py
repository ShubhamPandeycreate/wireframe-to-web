import base64
import io
import json
import logging

from fastapi import FastAPI, HTTPException
from PIL import Image, UnidentifiedImageError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .config import settings
from .schemas.payload import (
    GenerateRequest,
    EngineStatus,
    PreprocessRequest,
    PreprocessResponse,
)
from .services.gemini_service import stream_gemini, has_gemini_key, decode_base64_image
from .services.fallback_service import configured_providers
from .services.ollama_service import stream_ollama, check_ollama_status
from .services.preprocess import enhance_wireframe
from .services.cv_service import stream_cv
from .services.debug_view import pipeline_stages
from .services.detect import NotASketch

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Wireframe to Web Generator API",
    description="Transforms hand-drawn wireframes into production-ready Tailwind CSS web components.",
    version="1.0.0"
)

# CORS middleware for local frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/")
async def root():
    return {
        "status": "online",
        "service": "Wireframe to Web Component Generator",
        "default_engine": settings.DEFAULT_ENGINE
    }


@app.get("/api/status", response_model=EngineStatus)
async def get_engine_status():
    """Returns availability of Gemini API and local Ollama instance."""
    gemini_ok = has_gemini_key()
    ollama_ok, models = await check_ollama_status()

    return EngineStatus(
        gemini_available=gemini_ok,
        ollama_available=ollama_ok,
        ollama_models=models,
        active_engine=settings.DEFAULT_ENGINE,
        # Only a demo if no cloud provider at all can answer.
        demo_mode=not gemini_ok and not configured_providers(),
    )


@app.post("/api/preprocess", response_model=PreprocessResponse)
async def preprocess_photo(payload: PreprocessRequest):
    """Flatten and clean a photo of a paper wireframe before generation."""
    try:
        image_bytes, _ = decode_base64_image(payload.image)
    except Exception as exc:
        logger.warning("Rejected malformed image for preprocessing: %s", exc)
        raise HTTPException(
            status_code=400,
            detail="The uploaded image could not be decoded as a valid PNG or JPEG."
        )

    try:
        cleaned, page_detected = enhance_wireframe(image_bytes)
    except Exception as exc:
        logger.exception("Preprocessing failed")
        raise HTTPException(status_code=400, detail=f"Could not process the image: {exc}")

    encoded = base64.b64encode(cleaned).decode()
    return PreprocessResponse(
        image=f"data:image/png;base64,{encoded}",
        page_detected=page_detected,
    )


@app.post("/api/pipeline")
async def pipeline_view(payload: PreprocessRequest):
    """Every intermediate image of the classical pipeline, for inspection."""
    try:
        image_bytes, _ = decode_base64_image(payload.image)
        return pipeline_stages(image_bytes)
    except NotASketch as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.warning("Pipeline view failed: %s", exc)
        raise HTTPException(
            status_code=400,
            detail="The image could not be decoded as a valid PNG or JPEG."
        )


async def sse_token_generator(payload: GenerateRequest):
    """Wrap raw token stream in Server-Sent Events (SSE) data format."""
    # Instantly flush HTTP 200 response headers so client does not timeout during model reasoning
    yield ": ping\n\n"

    engine = payload.engine or settings.DEFAULT_ENGINE

    # Select generator
    if engine == "cv":
        token_stream = stream_cv(
            image=payload.image,
            prompt=payload.prompt,
            history=payload.history,
            current_code=payload.current_code
        )
    elif engine == "ollama":
        token_stream = stream_ollama(
            image=payload.image,
            prompt=payload.prompt,
            history=payload.history,
            current_code=payload.current_code
        )
    else:
        token_stream = stream_gemini(
            image=payload.image,
            prompt=payload.prompt,
            history=payload.history,
            current_code=payload.current_code
        )

    try:
        async for chunk in token_stream:
            if chunk:
                # Format as standard SSE event
                data = json.dumps({"token": chunk})
                yield f"data: {data}\n\n"
        # Send end of stream event
        yield "data: [DONE]\n\n"
    except Exception as e:
        err_data = json.dumps({"error": str(e)})
        yield f"data: {err_data}\n\n"


@app.post("/api/generate")
async def generate_component(payload: GenerateRequest):
    """SSE streaming endpoint for converting wireframe image / prompt to Tailwind HTML."""
    if not payload.image and not payload.prompt and not payload.current_code:
        raise HTTPException(
            status_code=400,
            detail="At least an image, prompt, or existing code must be provided."
        )

    # Validate here rather than inside the generator: once StreamingResponse has
    # begun, the status code is already sent and a failure can only surface as a
    # truncated stream.
    if payload.image:
        try:
            image_bytes, _ = decode_base64_image(payload.image)
            Image.open(io.BytesIO(image_bytes)).verify()
        except (ValueError, UnidentifiedImageError, OSError) as exc:
            logger.warning("Rejected malformed image payload: %s", exc)
            raise HTTPException(
                status_code=400,
                detail="The uploaded image could not be decoded as a valid PNG or JPEG."
            )

    return StreamingResponse(
        sse_token_generator(payload),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
