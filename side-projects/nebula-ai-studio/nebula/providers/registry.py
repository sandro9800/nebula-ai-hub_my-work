"""Provider registry and factory."""

from __future__ import annotations

from typing import Optional

from . import Provider, ModelInfo
from .openai import OpenAIProvider
from .nvidia import NVIDIAProvider
from .gemini import GeminiProvider
from .custom import CustomOpenAIProvider


class ProviderRegistry:
    """Registry for managing AI providers."""

    def __init__(self):
        self._providers: dict[str, Provider] = {}
        self._custom_configs: list[dict] = []

    def register_defaults(self) -> None:
        """Register built-in providers."""
        self._providers["openai"] = OpenAIProvider()
        self._providers["nvidia"] = NVIDIAProvider()
        self._providers["gemini"] = GeminiProvider()

    def register_custom(self, config: dict) -> None:
        """Register a custom OpenAI-compatible provider."""
        provider = CustomOpenAIProvider(
            api_key=config.get("api_key"),
            base_url=config.get("base_url"),
            models=[ModelInfo(**m) for m in config.get("models", [])] if config.get("models") else None,
            name=config.get("name", "Custom"),
        )
        provider_id = f"custom_{config.get('name', 'custom').lower().replace(' ', '_')}"
        self._providers[provider_id] = provider
        self._custom_configs.append(config)

    def get(self, provider_id: str) -> Optional[Provider]:
        """Get provider by ID."""
        return self._providers.get(provider_id)

    def get_all(self) -> list[Provider]:
        """Get all registered providers."""
        return list(self._providers.values())

    def get_by_label(self, label: str) -> Optional[Provider]:
        """Get provider by human-readable label."""
        for p in self._providers.values():
            if p.label == label:
                return p
        return None

    def list_all_models(self) -> list[ModelInfo]:
        """List all models from all providers."""
        models = []
        for provider in self._providers.values():
            models.extend(provider.list_models())
        return models

    def find_model(self, model_id: str) -> Optional[tuple[Provider, ModelInfo]]:
        """Find provider and model info for a model ID."""
        for provider in self._providers.values():
            for model in provider.list_models():
                if model.id == model_id:
                    return provider, model
        return None


# Global registry instance
registry = ProviderRegistry()