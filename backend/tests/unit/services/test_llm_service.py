"""Unit tests for the LLM service (provider abstraction and factory)."""

from unittest.mock import MagicMock, patch

import pytest

from app.exceptions import LLMError
from app.services.llm_service import (
    GeminiProvider,
    GroqProvider,
    LLMProvider,
    OllamaProvider,
    get_llm_provider,
    list_providers,
    _PROVIDER_MAP,
)


# ---------------------------------------------------------------------------
# test_groq_provider_initialization
# ---------------------------------------------------------------------------


def test_groq_provider_initialization():
    """GroqProvider should be instantiable and be an LLMProvider subclass."""
    provider = GroqProvider()
    assert isinstance(provider, LLMProvider)


def test_groq_provider_ask_success():
    """GroqProvider.ask should return the response content on success."""
    provider = GroqProvider()

    mock_chat = MagicMock()
    mock_response = MagicMock()
    mock_response.content = "Groq says hello"
    mock_chat.invoke.return_value = mock_response

    with patch("app.services.llm_service.ChatGroq", return_value=mock_chat):
        result = provider.ask("Hello", system="Be helpful")

    assert result == "Groq says hello"
    mock_chat.invoke.assert_called_once()


def test_groq_provider_ask_failure():
    """GroqProvider.ask should raise LLMError when the API call fails."""
    provider = GroqProvider()

    with patch("app.services.llm_service.ChatGroq") as mock_chat_cls:
        mock_chat = MagicMock()
        mock_chat.invoke.side_effect = Exception("API error")
        mock_chat_cls.return_value = mock_chat

        with pytest.raises(LLMError, match="Groq LLM call failed"):
            provider.ask("Hello")


def test_groq_provider_ask_list_content():
    """GroqProvider.ask should handle list content responses (multi-block)."""
    provider = GroqProvider()

    mock_block1 = MagicMock()
    mock_block1.text = "Part one"
    mock_block2 = MagicMock()
    mock_block2.text = "Part two"

    mock_chat = MagicMock()
    mock_response = MagicMock()
    mock_response.content = [mock_block1, mock_block2]
    mock_chat.invoke.return_value = mock_response

    with patch("app.services.llm_service.ChatGroq", return_value=mock_chat):
        result = provider.ask("Hello")

    assert "Part one" in result
    assert "Part two" in result


# ---------------------------------------------------------------------------
# test_gemini_provider_initialization
# ---------------------------------------------------------------------------


def test_gemini_provider_initialization():
    """GeminiProvider should be instantiable and be an LLMProvider subclass."""
    provider = GeminiProvider()
    assert isinstance(provider, LLMProvider)


def test_gemini_provider_ask_success():
    """GeminiProvider.ask should return the response content on success."""
    provider = GeminiProvider()

    mock_chat = MagicMock()
    mock_response = MagicMock()
    mock_response.content = "Gemini says hello"
    mock_chat.invoke.return_value = mock_response

    with patch("app.services.llm_service.ChatGoogleGenerativeAI", return_value=mock_chat):
        result = provider.ask("Hello")

    assert result == "Gemini says hello"


def test_gemini_provider_ask_failure():
    """GeminiProvider.ask should raise LLMError when the API call fails."""
    provider = GeminiProvider()

    with patch("app.services.llm_service.ChatGoogleGenerativeAI") as mock_cls:
        mock_chat = MagicMock()
        mock_chat.invoke.side_effect = Exception("API error")
        mock_cls.return_value = mock_chat

        with pytest.raises(LLMError, match="Gemini LLM call failed"):
            provider.ask("Hello")


# ---------------------------------------------------------------------------
# test_ollama_provider_initialization
# ---------------------------------------------------------------------------


def test_ollama_provider_initialization():
    """OllamaProvider should be instantiable and be an LLMProvider subclass."""
    provider = OllamaProvider()
    assert isinstance(provider, LLMProvider)


def test_ollama_provider_ask_success():
    """OllamaProvider.ask should return the response content on success."""
    provider = OllamaProvider()

    mock_chat = MagicMock()
    mock_response = MagicMock()
    mock_response.content = "Ollama says hello"
    mock_chat.invoke.return_value = mock_response

    with patch("app.services.llm_service.ChatOllama", return_value=mock_chat):
        result = provider.ask("Hello")

    assert result == "Ollama says hello"


def test_ollama_provider_ask_failure():
    """OllamaProvider.ask should raise LLMError when the API call fails."""
    provider = OllamaProvider()

    with patch("app.services.llm_service.ChatOllama") as mock_cls:
        mock_chat = MagicMock()
        mock_chat.invoke.side_effect = Exception("Connection refused")
        mock_cls.return_value = mock_chat

        with pytest.raises(LLMError, match="Ollama LLM call failed"):
            provider.ask("Hello")


# ---------------------------------------------------------------------------
# test_get_llm_provider_factory
# ---------------------------------------------------------------------------


def test_get_llm_provider_factory_groq():
    """get_llm_provider('groq') should return a GroqProvider instance."""
    provider = get_llm_provider("groq")
    assert isinstance(provider, GroqProvider)


def test_get_llm_provider_factory_gemini():
    """get_llm_provider('gemini') should return a GeminiProvider instance."""
    provider = get_llm_provider("gemini")
    assert isinstance(provider, GeminiProvider)


def test_get_llm_provider_factory_ollama():
    """get_llm_provider('ollama') should return an OllamaProvider instance."""
    provider = get_llm_provider("ollama")
    assert isinstance(provider, OllamaProvider)


def test_get_llm_provider_factory_default():
    """get_llm_provider(None) should use settings.LLM_PROVIDER."""
    with patch("app.services.llm_service.settings") as mock_settings:
        mock_settings.LLM_PROVIDER = "gemini"
        provider = get_llm_provider(None)
        assert isinstance(provider, GeminiProvider)


def test_get_llm_provider_factory_unknown():
    """get_llm_provider should raise LLMError for unknown provider names."""
    with pytest.raises(LLMError, match="Unknown LLM provider"):
        get_llm_provider("openai")


def test_get_llm_provider_factory_case_insensitive():
    """get_llm_provider should be case-insensitive."""
    provider = get_llm_provider("GROQ")
    assert isinstance(provider, GroqProvider)


# ---------------------------------------------------------------------------
# test_list_providers
# ---------------------------------------------------------------------------


def test_list_providers():
    """list_providers should return metadata for all three providers."""
    with patch("app.services.llm_service.settings") as mock_settings, \
         patch("app.services.llm_service._is_ollama_reachable", return_value=False):
        mock_settings.GROQ_API_KEY = "test-key"
        mock_settings.GROQ_MODEL = "test-groq-model"
        mock_settings.GEMINI_API_KEY = None
        mock_settings.GEMINI_MODEL = "test-gemini-model"
        mock_settings.OLLAMA_MODEL = "test-ollama-model"

        providers = list_providers()

    assert len(providers) == 3
    names = [p["name"] for p in providers]
    assert "groq" in names
    assert "gemini" in names
    assert "ollama" in names

    # Check groq is available (API key set)
    groq = next(p for p in providers if p["name"] == "groq")
    assert groq["available"] is True

    # Check gemini is not available (no API key)
    gemini = next(p for p in providers if p["name"] == "gemini")
    assert gemini["available"] is False

    # Check model is included
    assert groq["model"] == "test-groq-model"


def test_list_providers_ollama_reachable():
    """list_providers should mark Ollama as available when reachable."""
    with patch("app.services.llm_service.settings") as mock_settings, \
         patch("app.services.llm_service._is_ollama_reachable", return_value=True):
        mock_settings.GROQ_API_KEY = None
        mock_settings.GROQ_MODEL = "g"
        mock_settings.GEMINI_API_KEY = None
        mock_settings.GEMINI_MODEL = "ge"
        mock_settings.OLLAMA_MODEL = "o"

        providers = list_providers()

    ollama = next(p for p in providers if p["name"] == "ollama")
    assert ollama["available"] is True
