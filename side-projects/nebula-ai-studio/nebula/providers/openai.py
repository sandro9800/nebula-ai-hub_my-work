"""OpenAI provider adapter."""

from __future__ import annotations

import os
from typing import Iterator

from openai import OpenAI
from openai import APIError, AuthenticationError as OpenAIAuthError, RateLimitError as OpenAIRateLimitError

from . import Provider, ProviderError, AuthenticationError, RateLimitError, ModelNotFoundError
from . import ModelInfo, ChatMessage, ChatRequest, ChatResponse


class OpenAIProvider(Provider):
    """OpenAI API provider."""

    provider_id = "openai"
    label = "OpenAI"

    # Default models - can be overridden by config
    DEFAULT_MODELS = [
        ModelInfo("gpt-5-nano", "GPT-5 Nano", "openai", max_tokens=16384),
        ModelInfo("gpt-5-mini", "GPT-5 Mini", "openai", max_tokens=16384),
        ModelInfo("gpt-4.1-mini", "GPT-4.1 Mini", "openai", max_tokens=32768),
        ModelInfo("gpt-4o", "GPT-4o", "openai", max_tokens=16384),
        ModelInfo("gpt-4o-mini", "GPT-4o Mini", "openai", max_tokens=16384),
    ]

    def __init__(self, api_key: str | None = None, base_url: str | None = None, custom_models: list[ModelInfo] | None = None):
        self._api_key = api_key or os.getenv("OPENAI_API_KEY", "").strip()
        self._base_url = base_url or os.getenv("OPENAI_BASE_URL", "").strip() or None
        self._custom_models = custom_models
        self._client: OpenAI | None = None

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            if not self._api_key:
                raise AuthenticationError("OpenAI API key not configured")
            self._client = OpenAI(api_key=self._api_key, base_url=self._base_url)
        return self._client

    def validate_config(self) -> None:
        if not self._api_key:
            raise AuthenticationError("OpenAI API key not configured")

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