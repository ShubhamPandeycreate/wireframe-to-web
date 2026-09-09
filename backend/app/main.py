import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .config import settings
from .schemas.payload import GenerateRequest, EngineStatus
from .services.gemini_service import stream_gemini
from .services.ollama_service import stream_ollama, check_ollama_status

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
    gemini_ok = bool(settings.GEMINI_API_KEY and len(settings.GEMINI_API_KEY) > 5)
    ollama_ok, models = await check_ollama_status()

    return EngineStatus(
        gemini_available=gemini_ok,
        ollama_available=ollama_ok,
        ollama_models=models,
        active_engine=settings.DEFAULT_ENGINE
    )


async def sse_token_generator(payload: GenerateRequest):
    """Wrap raw token stream in Server-Sent Events (SSE) data format."""
    # Instantly flush HTTP 200 response headers so client does not timeout during model reasoning
    yield ": ping\n\n"

    engine = payload.engine or settings.DEFAULT_ENGINE

    # Select generator
    if engine == "ollama":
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
