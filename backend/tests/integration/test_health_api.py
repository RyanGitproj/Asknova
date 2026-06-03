"""Integration tests for the /health and /api/llm/providers endpoints."""

from unittest.mock import patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.main import create_app


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def client():
    """Create a test client for the FastAPI app (no DB needed for health checks)."""
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ---------------------------------------------------------------------------
# test_health_endpoint
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_health_endpoint(client):
    """GET /health should return status=healthy and version."""
    response = await client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert data["version"] == "1.0.0"


# ---------------------------------------------------------------------------
# test_llm_providers_endpoint
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_llm_providers_endpoint(client):
    """GET /api/llm/providers should return a list of provider metadata."""
    with patch("app.services.llm_service.settings") as mock_settings, \
         patch("app.services.llm_service._is_ollama_reachable", return_value=False):
        mock_settings.GROQ_API_KEY = "test-key"
        mock_settings.GROQ_MODEL = "test-groq"
        mock_settings.GEMINI_API_KEY = None
        mock_settings.GEMINI_MODEL = "test-gemini"
        mock_settings.OLLAMA_MODEL = "test-ollama"

        response = await client.get("/api/llm/providers")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 3

    names = [p["name"] for p in data]
    assert "groq" in names
    assert "gemini" in names
    assert "ollama" in names

    # Each provider should have name, model, and available fields
    for provider in data:
        assert "name" in provider
        assert "model" in provider
        assert "available" in provider


@pytest.mark.asyncio
async def test_llm_providers_groq_available_with_key(client):
    """GET /api/llm/providers should mark Groq as available when API key is set."""
    with patch("app.services.llm_service.settings") as mock_settings, \
         patch("app.services.llm_service._is_ollama_reachable", return_value=False):
        mock_settings.GROQ_API_KEY = "gsk_test123"
        mock_settings.GROQ_MODEL = "llama-3.3-70b-versatile"
        mock_settings.GEMINI_API_KEY = None
        mock_settings.GEMINI_MODEL = "gemini-2.0-flash"
        mock_settings.OLLAMA_MODEL = "qwen2.5:7b"

        response = await client.get("/api/llm/providers")

    data = response.json()
    groq = next(p for p in data if p["name"] == "groq")
    assert groq["available"] is True

    gemini = next(p for p in data if p["name"] == "gemini")
    assert gemini["available"] is False
