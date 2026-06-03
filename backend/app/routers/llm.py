"""LLM provider status and configuration endpoints for the AskNova API."""

from pydantic import BaseModel
from fastapi import APIRouter

from app.config import settings
from app.services.llm_service import list_providers

router = APIRouter(prefix="/api/llm", tags=["llm"])


class UpdateKeysRequest(BaseModel):
    """Schema for updating LLM API keys at runtime."""

    groq_api_key: str | None = None
    gemini_api_key: str | None = None
    ollama_base_url: str | None = None
    llm_provider: str | None = None


class KeysResponse(BaseModel):
    """Schema for returning the current LLM configuration (keys masked)."""

    groq_api_key_set: bool
    gemini_api_key_set: bool
    ollama_base_url: str
    llm_provider: str
    groq_model: str
    gemini_model: str
    ollama_model: str


@router.get("/providers")
async def get_providers() -> list[dict]:
    """List all available LLM providers with their status and configured model.

    Each entry contains:
        name      – the provider identifier (groq, gemini, ollama)
        model     – the default model configured for that provider
        available – whether the provider is ready to use
    """
    return list_providers()


@router.get("/keys", response_model=KeysResponse)
async def get_keys() -> KeysResponse:
    """Return the current LLM configuration with masked API keys.

    API keys are never returned in full — only a boolean indicating
    whether each key has been set.
    """
    return KeysResponse(
        groq_api_key_set=settings.GROQ_API_KEY is not None
        and len(settings.GROQ_API_KEY) > 0,
        gemini_api_key_set=settings.GEMINI_API_KEY is not None
        and len(settings.GEMINI_API_KEY) > 0,
        ollama_base_url=settings.OLLAMA_BASE_URL,
        llm_provider=settings.LLM_PROVIDER,
        groq_model=settings.GROQ_MODEL,
        gemini_model=settings.GEMINI_MODEL,
        ollama_model=settings.OLLAMA_MODEL,
    )


@router.post("/keys", response_model=KeysResponse)
async def update_keys(body: UpdateKeysRequest) -> KeysResponse:
    """Update LLM API keys at runtime.

    This allows the frontend Settings panel to configure providers
    without restarting the server. Keys are stored in memory only
    (not persisted to disk).
    """
    if body.groq_api_key is not None:
        settings.GROQ_API_KEY = body.groq_api_key
    if body.gemini_api_key is not None:
        settings.GEMINI_API_KEY = body.gemini_api_key
    if body.ollama_base_url is not None:
        settings.OLLAMA_BASE_URL = body.ollama_base_url
    if body.llm_provider is not None:
        settings.LLM_PROVIDER = body.llm_provider

    return KeysResponse(
        groq_api_key_set=settings.GROQ_API_KEY is not None
        and len(settings.GROQ_API_KEY) > 0,
        gemini_api_key_set=settings.GEMINI_API_KEY is not None
        and len(settings.GEMINI_API_KEY) > 0,
        ollama_base_url=settings.OLLAMA_BASE_URL,
        llm_provider=settings.LLM_PROVIDER,
        groq_model=settings.GROQ_MODEL,
        gemini_model=settings.GEMINI_MODEL,
        ollama_model=settings.OLLAMA_MODEL,
    )
