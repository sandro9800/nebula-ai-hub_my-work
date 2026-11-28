"""Configuration management for Lecture 06 improved scripts."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class ImageConfig(BaseSettings):
    """Image generation configuration."""
    model_config = SettingsConfigDict(env_prefix="IMAGE_", env_file=".env", extra="ignore")

    model: str = "gpt-image-2"
    quality: Literal["low", "medium", "high"] = "low"
    size: Literal["1024x1024", "1536x1024", "1024x1536"] = "1024x1024"
    output_dir: Path = Path("images")
    output_format: str = "png"
    timeout: float = 60.0
    max_retries: int = 3


class ChatConfig(BaseSettings):
    """Chat assistant configuration."""
    model_config = SettingsConfigDict(env_prefix="CHAT_", env_file=".env", extra="ignore")

    default_provider: Literal["openai", "nvidia", "gemini"] = "nvidia"
    default_model: str = "nvidia/nemotron-3.5-bolt-e4b"
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2048, ge=1, le=32768)
    system_prompt: str = (
        "You are an intelligent AI coding assistant. "
        "You specialize in Python, JavaScript, HTML/CSS, web development, debugging, "
        "software engineering, and code reviews. "
        "Give direct, useful answers. Write clean maintainable code. "
        "Explain important changes. Use Markdown formatting."
    )
    history_db: Path = Path("chat_history.db")
    timeout: float = 60.0
    max_retries: int = 3


class OpenAIConfig(BaseSettings):
    """OpenAI provider configuration."""
    model_config = SettingsConfigDict(env_prefix="OPENAI_", env_file=".env", extra="ignore")

    api_key: str = ""
    base_url: str | None = None
    organization: str | None = None


class NVIDIAConfig(BaseSettings):
    """NVIDIA provider configuration."""
    model_config = SettingsConfigDict(env_prefix="NVIDIA_", env_file=".env", extra="ignore")

    api_key: str = ""
    base_url: str = "https://integrate.api.nvidia.com/v1"


class GeminiConfig(BaseSettings):
    """Gemini provider configuration."""
    model_config = SettingsConfigDict(env_prefix="GEMINI_", env_file=".env", extra="ignore")

    api_key: str = ""


# Global config instances (lazy-loaded)
_image_config: ImageConfig | None = None
_chat_config: ChatConfig | None = None
_openai_config: OpenAIConfig | None = None
_nvidia_config: NVIDIAConfig | None = None
_gemini_config: GeminiConfig | None = None


def get_image_config() -> ImageConfig:
    global _image_config
    if _image_config is None:
        _image_config = ImageConfig()
        _image_config.output_dir.mkdir(parents=True, exist_ok=True)
    return _image_config


def get_chat_config() -> ChatConfig:
    global _chat_config
    if _chat_config is None:
        _chat_config = ChatConfig()
    return _chat_config


def get_openai_config() -> OpenAIConfig:
    global _openai_config
    if _openai_config is None:
        _openai_config = OpenAIConfig()
    return _openai_config


def get_nvidia_config() -> NVIDIAConfig:
    global _nvidia_config
    if _nvidia_config is None:
        _nvidia_config = NVIDIAConfig()
    return _nvidia_config


def get_gemini_config() -> GeminiConfig:
    global _gemini_config
    if _gemini_config is None:
        _gemini_config = GeminiConfig()
    return _gemini_config
