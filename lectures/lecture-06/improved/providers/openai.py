"""OpenAI provider implementation."""

from __future__ import annotations

import base64
import os
from typing import AsyncIterator

from openai import AsyncOpenAI
from openai import APIError, AuthenticationError as OpenAIAuthError, RateLimitError as OpenAIRateLimitError

from . import (
    AIProvider, ProviderError, AuthenticationError, RateLimitError, ModelNotFoundError,
    ModelInfo, ChatMessage, ChatRequest, ChatResponse,
)
from ..config import get_openai_config


class OpenAIProvider:
    """OpenAI API provider."""

    provider_id = "openai"
    label = "OpenAI"

    DEFAULT_MODELS = [
        ModelInfo("gpt-5-nano", "GPT-5 Nano", "openai", max_tokens=16384),
        ModelInfo("gpt-5-mini", "GPT-5 Mini", "openai", max_tokens=16384),
        ModelInfo("gpt-4.1-mini", "GPT-4.1 Mini", "openai", max_tokens=32768),
        ModelInfo("gpt-4o", "GPT-4o", "openai", max_tokens=16384),
        ModelInfo("gpt-4o-mini", "GPT-4o Mini", "openai", max_tokens=16384),
    ]

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        config = get_openai_config()
        self._api_key = api_key or config.api_key
        self._base_url = base_url or config.base_url
        self._client: AsyncOpenAI | None = None

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            if not self._api_key:
                raise AuthenticationError("OpenAI API key not configured")
            self._client = AsyncOpenAI(api_key=self._api_key, base_url=self._base_url)
        return self._client

    def validate_config(self) -> None:
        if not self._api_key:
            raise AuthenticationError("OpenAI API key not configured")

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

    # Image generation
    async def generate_image(
        self,
        prompt: str,
        model: str = "gpt-image-2",
        size: str = "1024x1024",
        quality: str = "low",
    ) -> bytes:
        self.validate_config()
        try:
            response = await self.client.images.generate(
                model=model,
                prompt=prompt,
                size=size,
                quality=quality,
                output_format="png",
                n=1,
            )
            image_b64 = response.data[0].b64_json
            if not image_b64:
                raise ProviderError("No image data received")
            return base64.b64decode(image_b64)
        except OpenAIAuthError as e:
            raise AuthenticationError(str(e)) from e
        except OpenAIRateLimitError as e:
            raise RateLimitError(str(e)) from e
        except APIError as e:
            raise ProviderError(str(e)) from e
