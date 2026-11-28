"""Provider abstraction for AI models."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator, Protocol


@dataclass(frozen=True)
class ModelInfo:
    """Information about a model."""
    id: str
    label: str
    provider: str
    supports_streaming: bool = True
    max_tokens: int = 4096


@dataclass(frozen=True)
class ChatMessage:
    """A single chat message."""
    role: str  # "system", "user", "assistant"
    content: str


@dataclass(frozen=True)
class ChatRequest:
    """Request for chat completion."""
    messages: list[ChatMessage]
    model: str
    temperature: float = 0.7
    max_tokens: int = 2048
    system_prompt: str = ""


@dataclass(frozen=True)
class ChatResponse:
    """Response from chat completion."""
    content: str
    model: str
    usage: dict | None = None


class ProviderError(Exception):
    """Base exception for provider errors."""
    pass


class AuthenticationError(ProviderError):
    """Authentication failed."""
    pass


class RateLimitError(ProviderError):
    """Rate limit exceeded."""
    pass


class ModelNotFoundError(ProviderError):
    """Model not available."""
    pass


class AIProvider(Protocol):
    """Protocol for AI providers."""

    @property
    def provider_id(self) -> str:
        """Unique provider identifier."""
        ...

    @property
    def label(self) -> str:
        """Human-readable label."""
        ...

    def list_models(self) -> list[ModelInfo]:
        """List available models."""
        ...

    async def chat(self, request: ChatRequest) -> ChatResponse:
        """Non-streaming chat completion."""
        ...

    async def stream_chat(self, request: ChatRequest) -> AsyncIterator[str]:
        """Streaming chat completion."""
        ...

    def validate_config(self) -> None:
        """Validate provider configuration."""
        ...

    def supports_model(self, model_id: str) -> bool:
        """Check if provider supports a model."""
        return any(m.id == model_id for m in self.list_models())


# Provider registry
_providers: dict[str, AIProvider] = {}


def register_provider(provider: AIProvider) -> None:
    """Register a provider."""
    _providers[provider.provider_id] = provider


def get_provider(provider_id: str) -> AIProvider | None:
    """Get provider by ID."""
    return _providers.get(provider_id)


def get_all_providers() -> list[AIProvider]:
    """Get all registered providers."""
    return list(_providers.values())
