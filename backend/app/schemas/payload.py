from typing import List, Optional, Literal
from pydantic import BaseModel, Field

# A 1024x1024 PNG sketch base64-encodes to roughly 1 MB; 8 MB leaves ample room
# for photo uploads while keeping a single request from exhausting memory.
MAX_IMAGE_CHARS = 8 * 1024 * 1024
MAX_PROMPT_CHARS = 16_000
MAX_CODE_CHARS = 200_000
MAX_HISTORY_ITEMS = 40


class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str = Field(..., max_length=MAX_CODE_CHARS)


class GenerateRequest(BaseModel):
    image: Optional[str] = Field(
        None,
        max_length=MAX_IMAGE_CHARS,
        description="Base64-encoded PNG/JPEG data URL or raw base64 string of wireframe sketch"
    )
    prompt: Optional[str] = Field(
        "",
        max_length=MAX_PROMPT_CHARS,
        description="Optional textual instruction or refinement prompt"
    )
    history: List[ChatMessage] = Field(
        default_factory=list,
        max_length=MAX_HISTORY_ITEMS,
        description="Conversation turns for iterative refinement"
    )
    current_code: Optional[str] = Field(
        None,
        max_length=MAX_CODE_CHARS,
        description="Current HTML code for contextual refinement"
    )
    engine: Optional[Literal["gemini", "ollama", "cv"]] = Field(
        None,
        description="Override active engine: gemini, ollama, or cv (classical pipeline)"
    )


class PreprocessRequest(BaseModel):
    image: str = Field(
        ...,
        max_length=MAX_IMAGE_CHARS,
        description="Base64-encoded photo of a paper wireframe, as a data URL or raw base64"
    )


class PreprocessResponse(BaseModel):
    image: str = Field(..., description="Cleaned PNG as a base64 data URL")
    page_detected: bool = Field(
        ...,
        description="True when a sheet of paper was found and flattened to a rectangle"
    )


class EngineStatus(BaseModel):
    gemini_available: bool
    ollama_available: bool
    ollama_models: List[str] = Field(default_factory=list)
    active_engine: str
    demo_mode: bool = Field(
        False,
        description="True when no Gemini key is set and the canned demo component is served"
    )
