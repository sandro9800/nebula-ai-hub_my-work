"""NVIDIA API provider adapter."""

from __future__ import annotations

import os
from typing import Iterator

from openai import OpenAI
from openai import APIError, AuthenticationError as OpenAIAuthError, RateLimitError as OpenAIRateLimitError

from . import Provider, ProviderError, AuthenticationError, RateLimitError, ModelNotFoundError
from . import ModelInfo, ChatMessage, ChatRequest, ChatResponse


class NVIDIAProvider(Provider):
    """NVIDIA API provider (OpenAI-compatible)."""

    provider_id = "nvidia"
    label = "NVIDIA"

    DEFAULT_MODELS = [
        ModelInfo("nvidia/nemotron-3.5-bolt-e4b", "Nemotron 3.5 Bolt", "nvidia", max_tokens=4096),
        ModelInfo("moonshotai/kimi-k3.1-pro", "Kimi K3.1 Pro", "nvidia", max_tokens=32768),
        ModelInfo("meta/llama-3.3-70b-instruct", "Llama 3.3 70B", "nvidia", max_tokens=8192),
        ModelInfo("microsoft/phi-4", "Phi-4", "nvidia", max_tokens=4096),
    ]

    DEFAULT_BASE_URL = "https://integrate.api.nvidia.com/v1"

    def __init__(self, api_key: str | None = None, base_url: str | None = None, custom_models: list[ModelInfo] | None = None):
        self._api_key = api_key or os.getenv("NVIDIA_API_KEY", "").strip()
        self._base_url = base_url or os.getenv("NVIDIA_BASE_URL", "").strip() or self.DEFAULT_BASE_URL
        self._custom_models = custom_models
        self._client: OpenAI | None = None

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            if not self._api_key:
                raise AuthenticationError("NVIDIA API key not configured")
            self._client = OpenAI(api_key=self._api_key, base_url=self._base_url)
        return self._client

    def validate_config(self) -> None:
        if not self._api_key:
            raise AuthenticationError("NVIDIA API key not configured")

    def list_models(self) -> list[ModelInfo]:
        if self._custom_models:
            return self._custom_models
        return self.DEFAULT_MODELS

    def _convert_messages(self, request: ChatRequest) -> list[dict]:
        messages = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        for msg in request.messages:
            messages.append({"role": msg.role, "content": msg.content})
        return messages

    def chat(self, request: ChatRequest) -> ChatResponse:
        self.validate_config()
        try:
            response = self.client.chat.completions.create(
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

    def stream_chat(self, request: ChatRequest) -> Iterator[str]:
        self.validate_config()
        try:
            stream = self.client.chat.completions.create(
                model=request.model,
                messages=self._convert_messages(request),
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                stream=True,
            )
            for chunk in stream:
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