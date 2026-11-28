"""Provider abstraction layer for AI models."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Iterator, Optional


@dataclass(frozen=True)
class ModelInfo:
    """Information about a model."""
    id: str
    label: str
    provider: str
    supports_streaming: bool = True
    supports_images: bool = False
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


class Provider(ABC):
    """Abstract base class for AI providers."""

    @property
    @abstractmethod
    def provider_id(self) -> str:
        """Unique provider identifier."""
        pass

    @property
    @abstractmethod
    def label(self) -> str:
        """Human-readable label."""
        pass

    @abstractmethod
    def list_models(self) -> list[ModelInfo]:
        """List available models for this provider."""
        pass

    @abstractmethod
    def chat(self, request: ChatRequest) -> ChatResponse:
        """Non-streaming chat completion."""
        pass

    @abstractmethod
    def stream_chat(self, request: ChatRequest) -> Iterator[str]:
        """Streaming chat completion. Yields text chunks."""
        pass

    def validate_config(self) -> None:
        """Validate provider configuration. Raises AuthenticationError if invalid."""
        pass

    def supports_model(self, model_id: str) -> bool:
        """Check if provider supports a model."""
        return any(m.id == model_id for m in self.list_models())