import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.8-flash"
    # Tried in order after GEMINI_MODEL; comma-separated. The free tier allows
    # 20 requests a day *per model*, so each extra model here is another 20, and
    # the Lite models run on separate capacity that stays up when Flash is busy.
    GEMINI_FALLBACK_MODEL: str = "gemini-3.7-flash,gemini-3.6-flash,gemini-3.5-flash,gemini-flash-latest,gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-flash-lite-latest"
    # Per-attempt deadline for a Gemini call, in milliseconds. A multimodal
    # generation routinely runs tens of seconds; the API also refuses anything
    # under 10000 outright.
    GEMINI_TIMEOUT_MS: int = 45000
    # Cloud fallbacks, tried in this order when Gemini cannot answer. A
    # provider is skipped unless its key is set.
    OPENROUTER_API_KEY: str = ""
    # Groq is tried first: seconds, not minutes. It serves no image-reading
    # model, so it is sent the classical detector's description of the sketch
    # instead of the picture. Its free limit is 8,000 tokens a minute per model,
    # about two pages, hence three models.
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b,qwen/qwen3.8-27b,openai/gpt-oss-20b"
    # OpenRouter reads the sketch itself. Named free models first; they are
    # often throttled, and then its free router takes whatever is available,
    # which is slow (minutes) but answers.
    OPENROUTER_MODEL: str = (
        "google/gemma-4-31b-it:free,google/gemma-4-26b-a4b-it:free,openrouter/free"
    )
    DEFAULT_ENGINE: str = "gemini"  # "gemini" or "ollama"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen3-vl:2b"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env", os.path.join(os.path.dirname(__file__), "..", ".env")),
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
