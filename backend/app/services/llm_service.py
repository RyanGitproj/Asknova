"""LLM provider abstraction layer using LangChain.

Provides a unified interface for different LLM backends (Groq, Gemini, Ollama)
with a factory function for provider selection based on configuration.
"""

import logging
import urllib.request
import urllib.error
from abc import ABC, abstractmethod
from typing import Iterator

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama

from app.config import settings
from app.exceptions import LLMError

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    def ask(self, prompt: str, system: str = "") -> str:
        """Send a prompt to the LLM and return the response content string.

        Args:
            prompt: The user message / question.
            system: Optional system prompt to set context.

        Returns:
            The LLM response as a plain string.

        Raises:
            LLMError: If the LLM call fails for any reason.
        """

    @abstractmethod
    def stream(self, prompt: str, system: str = "") -> Iterator[str]:
        """Send a prompt to the LLM and yield response tokens as they arrive.

        Args:
            prompt: The user message / question.
            system: Optional system prompt to set context.

        Yields:
            Chunks of the LLM response as plain strings.

        Raises:
            LLMError: If the LLM call fails for any reason.
        """


class GroqProvider(LLMProvider):
    """LLM provider backed by Groq (e.g. LLaMA models)."""

    def ask(self, prompt: str, system: str = "") -> str:
        try:
            chat = ChatGroq(
                api_key=settings.GROQ_API_KEY,
                model=settings.GROQ_MODEL,
                temperature=0.1,
                max_tokens=4096,
            )
            messages = []
            if system:
                messages.append(SystemMessage(content=system))
            messages.append(HumanMessage(content=prompt))

            response = chat.invoke(messages)
            content = response.content
            if isinstance(content, list):
                # Some models return a list of content blocks
                content = " ".join(
                    block.text if hasattr(block, "text") else str(block)
                    for block in content
                )
            return content
        except Exception as exc:
            logger.error("Groq LLM call failed: %s", exc)
            raise LLMError(f"Groq LLM call failed: {exc}") from exc

    def stream(self, prompt: str, system: str = "") -> Iterator[str]:
        try:
            chat = ChatGroq(
                api_key=settings.GROQ_API_KEY,
                model=settings.GROQ_MODEL,
                temperature=0.1,
                max_tokens=4096,
            )
            messages = []
            if system:
                messages.append(SystemMessage(content=system))
            messages.append(HumanMessage(content=prompt))

            for chunk in chat.stream(messages):
                content = chunk.content
                if isinstance(content, list):
                    text = " ".join(
                        block.text if hasattr(block, "text") else str(block)
                        for block in content
                    )
                else:
                    text = content
                if text:
                    yield text
        except Exception as exc:
            logger.error("Groq LLM stream failed: %s", exc)
            raise LLMError(f"Groq LLM stream failed: {exc}") from exc


class GeminiProvider(LLMProvider):
    """LLM provider backed by Google Gemini."""

    def ask(self, prompt: str, system: str = "") -> str:
        try:
            chat = ChatGoogleGenerativeAI(
                google_api_key=settings.GEMINI_API_KEY,
                model=settings.GEMINI_MODEL,
                temperature=0.1,
                max_output_tokens=4096,
            )
            messages = []
            if system:
                messages.append(SystemMessage(content=system))
            messages.append(HumanMessage(content=prompt))

            response = chat.invoke(messages)
            content = response.content
            if isinstance(content, list):
                content = " ".join(
                    block.text if hasattr(block, "text") else str(block)
                    for block in content
                )
            return content
        except Exception as exc:
            logger.error("Gemini LLM call failed: %s", exc)
            raise LLMError(f"Gemini LLM call failed: {exc}") from exc

    def stream(self, prompt: str, system: str = "") -> Iterator[str]:
        try:
            chat = ChatGoogleGenerativeAI(
                google_api_key=settings.GEMINI_API_KEY,
                model=settings.GEMINI_MODEL,
                temperature=0.1,
                max_output_tokens=4096,
            )
            messages = []
            if system:
                messages.append(SystemMessage(content=system))
            messages.append(HumanMessage(content=prompt))

            for chunk in chat.stream(messages):
                content = chunk.content
                if isinstance(content, list):
                    text = " ".join(
                        block.text if hasattr(block, "text") else str(block)
                        for block in content
                    )
                else:
                    text = content
                if text:
                    yield text
        except Exception as exc:
            logger.error("Gemini LLM stream failed: %s", exc)
            raise LLMError(f"Gemini LLM stream failed: {exc}") from exc


class OllamaProvider(LLMProvider):
    """LLM provider backed by a local Ollama instance."""

    def ask(self, prompt: str, system: str = "") -> str:
        try:
            chat = ChatOllama(
                base_url=settings.OLLAMA_BASE_URL,
                model=settings.OLLAMA_MODEL,
                temperature=0.1,
            )
            messages = []
            if system:
                messages.append(SystemMessage(content=system))
            messages.append(HumanMessage(content=prompt))

            response = chat.invoke(messages)
            content = response.content
            if isinstance(content, list):
                content = " ".join(
                    block.text if hasattr(block, "text") else str(block)
                    for block in content
                )
            return content
        except Exception as exc:
            logger.error("Ollama LLM call failed: %s", exc)
            raise LLMError(f"Ollama LLM call failed: {exc}") from exc

    def stream(self, prompt: str, system: str = "") -> Iterator[str]:
        try:
            chat = ChatOllama(
                base_url=settings.OLLAMA_BASE_URL,
                model=settings.OLLAMA_MODEL,
                temperature=0.1,
            )
            messages = []
            if system:
                messages.append(SystemMessage(content=system))
            messages.append(HumanMessage(content=prompt))

            for chunk in chat.stream(messages):
                content = chunk.content
                if isinstance(content, list):
                    text = " ".join(
                        block.text if hasattr(block, "text") else str(block)
                        for block in content
                    )
                else:
                    text = content
                if text:
                    yield text
        except Exception as exc:
            logger.error("Ollama LLM stream failed: %s", exc)
            raise LLMError(f"Ollama LLM stream failed: {exc}") from exc


_PROVIDER_MAP: dict[str, type[LLMProvider]] = {
    "groq": GroqProvider,
    "gemini": GeminiProvider,
    "ollama": OllamaProvider,
}


def get_llm_provider(provider_name: str | None = None) -> LLMProvider:
    """Factory function to retrieve an LLM provider instance.

    Args:
        provider_name: One of "groq", "gemini", "ollama".
            If ``None``, falls back to ``settings.LLM_PROVIDER``.

    Returns:
        An instantiated LLMProvider.

    Raises:
        LLMError: If the requested provider name is not recognised.
    """
    name = provider_name or settings.LLM_PROVIDER
    name = name.lower().strip()

    provider_cls = _PROVIDER_MAP.get(name)
    if provider_cls is None:
        available = ", ".join(sorted(_PROVIDER_MAP.keys()))
        raise LLMError(
            f"Unknown LLM provider '{name}'. Available providers: {available}"
        )

    return provider_cls()


def _is_ollama_reachable() -> bool:
    """Check whether the Ollama server is reachable at the configured URL."""
    try:
        url = f"{settings.OLLAMA_BASE_URL}/api/tags"
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=3):
            return True
    except Exception:
        return False


def list_providers() -> list[dict]:
    """Return metadata for every supported LLM provider.

    Each entry contains:
        name – the provider identifier
        model – the default model configured for that provider
        available – whether the provider is ready to use (API key set or server reachable)
    """
    providers = [
        {
            "name": "groq",
            "model": settings.GROQ_MODEL,
            "available": settings.GROQ_API_KEY is not None and len(settings.GROQ_API_KEY) > 0,
        },
        {
            "name": "gemini",
            "model": settings.GEMINI_MODEL,
            "available": settings.GEMINI_API_KEY is not None and len(settings.GEMINI_API_KEY) > 0,
        },
        {
            "name": "ollama",
            "model": settings.OLLAMA_MODEL,
            "available": _is_ollama_reachable(),
        },
    ]
    return providers
