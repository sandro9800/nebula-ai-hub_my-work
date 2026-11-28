"""Google Gemini provider implementation."""

from __future__ import annotations

import os
from typing import AsyncIterator

from google import genai
from google.genai import errors as genai_errors

from . import (
    AIProvider, ProviderError, AuthenticationError, RateLimitError, ModelNotFoundError,
    ModelInfo, ChatMessage, ChatRequest, ChatResponse,
)
from ..config import get_gemini_config


class GeminiProvider:
    """Google Gemini API provider."""

    provider_id = "gemini"
    label = "Google Gemini"

    DEFAULT_MODELS = [
        ModelInfo("gemini-3.8-flash", "Gemini 3.8 Flash", "gemini", max_tokens=8192),
        ModelInfo("gemini-3.5-flash", "Gemini 3.5 Flash", "gemini", max_tokens=8192),
        ModelInfo("gemini-3.5-pro", "Gemini 3.5 Pro", "gemini", max_tokens=32768),
    ]

    def __init__(self, api_key: str | None = None):
        config = get_gemini_config()
        self._api_key = api_key or config.api_key
        self._client: genai.Client | None = None

    @property
    def client(self) -> genai.Client:
        if self._client is None:
            if not self._api_key:
                raise AuthenticationError("Gemini API key not configured")
            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def validate_config(self) -> None:
        if not self._api_key:
            raise AuthenticationError("Gemini API key not configured")

    def list_models(self) -> list[ModelInfo]:
        return self.DEFAULT_MODELS

    def _convert_messages(self, request: ChatRequest) -> list[str]:
        parts = []
        if request.system_prompt:
            parts.append(request.system_prompt)
        for msg in request.messages:
            prefix = "User: " if msg.role == "user" else "Assistant: "
            parts.append(f"{prefix}{msg.content}")
        return parts

    async def chat(self, request: ChatRequest) -> ChatResponse:
        self.validate_config()
        try:
            contents = self._convert_messages(request)
            response = await self.client.models.generate_content(
                model=request.model,
                contents=contents,
                config={
                    "temperature": request.temperature,
                    "max_output_tokens": request.max_tokens,
                },
            )
            content = response.text or ""
            usage = None
            if hasattr(response, "usage_metadata") and response.usage_metadata:
                usage = {
                    "prompt_tokens": response.usage_metadata.prompt_token_count or 0,
                    "completion_tokens": response.usage_metadata.candidates_token_count or 0,
                    "total_tokens": response.usage_metadata.total_token_count or 0,
                }
            return ChatResponse(content=content, model=request.model, usage=usage)
        except genai_errors.APIError as e:
            msg = str(e).lower()
            if "api key" in msg or "unauthorized" in msg or "401" in msg:
                raise AuthenticationError(str(e)) from e
            if "rate limit" in msg or "quota" in msg or "429" in msg:
                raise RateLimitError(str(e)) from e
            if "model" in msg and "not found" in msg:
                raise ModelNotFoundError(f"Model '{request.model}' not found") from e
            raise ProviderError(str(e)) from e

    async def stream_chat(self, request: ChatRequest) -> AsyncIterator[str]:
        self.validate_config()
        try:
            contents = self._convert_messages(request)
            stream = await self.client.models.generate_content_stream(
                model=request.model,
                contents=contents,
                config={
                    "temperature": request.temperature,
                    "max_output_tokens": request.max_tokens,
                },
            )
            async for chunk in stream:
                if chunk.text:
                    yield chunk.text
        except genai_errors.APIError as e:
            msg = str(e).lower()
            if "api key" in msg or "unauthorized" in msg or "401" in msg:
                raise AuthenticationError(str(e)) from e
            if "rate limit" in msg or "quota" in msg or "429" in msg:
                raise RateLimitError(str(e)) from e
            if "model" in msg and "not found" in msg:
                raise ModelNotFoundError(f"Model '{request.model}' not found") from e
            raise ProviderError(str(e)) from e
