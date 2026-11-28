"""Custom OpenAI-compatible endpoint provider."""

from __future__ import annotations

import os
from typing import Iterator

from openai import OpenAI
from openai import APIError, AuthenticationError as OpenAIAuthError, RateLimitError as OpenAIRateLimitError

from . import Provider, ProviderError, AuthenticationError, RateLimitError, ModelNotFoundError
from . import ModelInfo, ChatMessage, ChatRequest, ChatResponse


class CustomOpenAIProvider(Provider):
    """Custom OpenAI-compatible endpoint provider."""

    provider_id = "custom"
    label = "Custom OpenAI-Compatible"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        models: list[ModelInfo] | None = None,
        name: str = "Custom",
    ):
        self._api_key = api_key or os.getenv("CUSTOM_API_KEY", "").strip()
        self._base_url = base_url or os.getenv("CUSTOM_BASE_URL", "").strip()
        self._name = name or os.getenv("CUSTOM_NAME", "Custom").strip()
        self._models = models
        self._client: OpenAI | None = None

        if not self._base_url:
            raise ValueError("Custom provider requires base_url")

    @property
    def provider_id(self) -> str:
        return "custom"

    @property
    def label(self) -> str:
        return self._name

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            if not self._api_key:
                raise AuthenticationError(f"{self._name} API key not configured")
            self._client = OpenAI(api_key=self._api_key, base_url=self._base_url)
        return self._client

    def validate_config(self) -> None:
        if not self._api_key:
            raise AuthenticationError(f"{self._name} API key not configured")
        if not self._base_url:
            raise ValueError(f"{self._name} base_url not configured")

    def list_models(self) -> list[ModelInfo]:
        if self._models:
            return self._models
        # Return a generic model if none configured
        return [ModelInfo("custom-model", "Custom Model", self.provider_id, max_tokens=4096)]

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