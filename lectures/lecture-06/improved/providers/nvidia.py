"""NVIDIA provider implementation."""

from __future__ import annotations

import os
from typing import AsyncIterator

from openai import AsyncOpenAI
from openai import APIError, AuthenticationError as OpenAIAuthError, RateLimitError as OpenAIRateLimitError

from . import (
    AIProvider, ProviderError, AuthenticationError, RateLimitError, ModelNotFoundError,
    ModelInfo, ChatMessage, ChatRequest, ChatResponse,
)
from ..config import get_nvidia_config


class NVIDIAProvider:
    """NVIDIA API provider (OpenAI-compatible)."""

    provider_id = "nvidia"
    label = "NVIDIA"

    DEFAULT_MODELS = [
        ModelInfo("nvidia/nemotron-3.5-bolt-e4b", "Nemotron 3.5 Bolt", "nvidia", max_tokens=4096),
        ModelInfo("moonshotai/kimi-k3.1-pro", "Kimi K3.1 Pro", "nvidia", max_tokens=32768),
        ModelInfo("meta/llama-3.3-70b-instruct", "Llama 3.3 70B", "nvidia", max_tokens=8192),
        ModelInfo("microsoft/phi-4", "Phi-4", "nvidia", max_tokens=4096),
    ]

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        config = get_nvidia_config()
        self._api_key = api_key or config.api_key
        self._base_url = base_url or config.base_url
        self._client: AsyncOpenAI | None = None

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            if not self._api_key:
                raise AuthenticationError("NVIDIA API key not configured")
            self._client = AsyncOpenAI(api_key=self._api_key, base_url=self._base_url)
        return self._client

    def validate_config(self) -> None:
        if not self._api_key:
            raise AuthenticationError("NVIDIA API key not configured")

    def list_models(self) -> list[ModelInfo]:
        return self.DEFAULT_MODELS

    def _convert_messages(self, request: ChatRequest) -> list[dict]:
        messages = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        for msg in request.messages:
            messages.append({"role": msg.role, "content": msg.content})
        return messages

    async def chat(self, request: ChatRequest) -> ChatResponse:
        self.validate_config()
        try:
            response = await self.client.chat.completions.create(
                model=request.model,
                messages=self._convert_messages(request),
                temperature=request.temperature,
                max_tokens=request.max_tokens,
            )
            content = response.choices[0].message.content or ""
            usage = None
            if response.usage:
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                }
            return ChatResponse(content=content, model=request.model, usage=usage)
        except OpenAIAuthError as e:
            raise AuthenticationError(str(e)) from e
        except OpenAIRateLimitError as e:
            raise RateLimitError(str(e)) from e
        except APIError as e:
            if "model" in str(e).lower() and "not found" in str(e).lower():
                raise ModelNotFoundError(f"Model '{request.model}' not found") from e
            raise ProviderError(str(e)) from e

    async def stream_chat(self, request: ChatRequest) -> AsyncIterator[str]:
        self.validate_config()
        try:
            stream = await self.client.chat.completions.create(
                model=request.model,
                messages=self._convert_messages(request),
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                stream=True,
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta
                if delta.content:
                    yield delta.content
        except OpenAIAuthError as e:
            raise AuthenticationError(str(e)) from e
        except OpenAIRateLimitError as e:
            raise RateLimitError(str(e)) from e
        except APIError as e:
            if "model" in str(e).lower() and "not found" in str(e).lower():
                raise ModelNotFoundError(f"Model '{request.model}' not found") from e
            raise ProviderError(str(e)) from e
