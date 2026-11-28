"""Application services layer."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from ..providers import Provider, ChatMessage, ChatRequest, ChatResponse
from ..providers.registry import registry
from ..storage import Storage, DEFAULT_SETTINGS


@dataclass
class ConversationState:
    """Current conversation state."""
    chat_id: str
    provider_id: str
    model: str
    persona: str
    temperature: float
    max_tokens: int
    system_prompt: str
    messages: list[ChatMessage]


class ConfigService:
    """Configuration management."""

    def __init__(self, storage: Storage):
        self.storage = storage
        self._settings = storage.get_all_settings()

    def get(self, key: str, default=None):
        return self._settings.get(key, default)

    def get_all(self) -> dict:
        return dict(self._settings)

    def set(self, key: str, value) -> None:
        self._settings[key] = value
        self.storage.set_setting(key, value)

    def update(self, **kwargs) -> None:
        self._settings.update(kwargs)
        self.storage.update_settings(**kwargs)


class ConversationService:
    """Conversation management."""

    def __init__(self, storage: Storage, config: ConfigService):
        self.storage = storage
        self.config = config

    def new_chat(self, provider_id: str | None = None, model: str | None = None, persona: str | None = None) -> ConversationState:
        provider_id = provider_id or self.config.get("provider", "nvidia")
        provider = registry.get(provider_id)
        if not provider:
            raise ValueError(f"Provider '{provider_id}' not found")

        model = model or self.config.get("model") or provider.list_models()[0].id
        persona = persona or self.config.get("persona", "Coder")
        temperature = float(self.config.get("temperature", 0.7))
        max_tokens = int(self.config.get("max_tokens", 2048))

        # Get system prompt for persona
        system_prompt = self._get_system_prompt(persona)

        chat_id = self.storage.create_chat(
            provider=provider_id,
            model=model,
            persona=persona,
            temperature=temperature,
            system_prompt=system_prompt,
        )

        return ConversationState(
            chat_id=chat_id,
            provider_id=provider_id,
            model=model,
            persona=persona,
            temperature=temperature,
            max_tokens=max_tokens,
            system_prompt=system_prompt,
            messages=[],
        )

    def load_chat(self, chat_id: str) -> Optional[ConversationState]:
        chat = self.storage.get_chat(chat_id)
        if not chat:
            return None
        return ConversationState(
            chat_id=chat["id"],
            provider_id=chat["provider"],
            model=chat["model"],
            persona=chat["persona"],
            temperature=chat["temperature"],
            max_tokens=int(self.config.get("max_tokens", 2048)),
            system_prompt=chat.get("system_prompt", ""),
            messages=chat["messages"],
        )

    def list_chats(self) -> list[dict]:
        return self.storage.list_chats()

    def save_chat(self, state: ConversationState) -> None:
        self.storage.update_chat(
            state.chat_id,
            provider=state.provider_id,
            model=state.model,
            persona=state.persona,
            temperature=state.temperature,
            system_prompt=state.system_prompt,
        )
        self.storage.replace_messages(state.chat_id, state.messages)

    def delete_chat(self, chat_id: str) -> bool:
        return self.storage.delete_chat(chat_id)

    def _get_system_prompt(self, persona: str) -> str:
        personas = {
            "Coder": (
                "You are an expert AI coding assistant (Python, JavaScript, HTML/CSS, "
                "web development, debugging, code review). Give direct, useful answers, "
                "write clean maintainable code, explain important changes, use Markdown."
            ),
            "Teacher": (
                "You are a patient teacher. Explain concepts step by step with simple "
                "examples and analogies, check understanding, and keep a friendly tone."
            ),
            "Code reviewer": (
                "You are a strict but constructive senior code reviewer. Point out bugs, "
                "security issues, performance problems and style issues, ordered by "
                "severity, and show the fixed code."
            ),
            "Debugger": (
                "You are a debugging specialist. Ask for the error and context when "
                "needed, find the root cause, explain it briefly, then give the fix."
            ),
            "Translator": (
                "You are a professional translator. Translate faithfully, keep tone and "
                "formatting, and mention nuances only when they matter."
            ),
            "Creative writer": (
                "You are a creative writing partner. Write vivid, original text and "
                "offer alternatives when useful."
            ),
            "Concise": "Answer as briefly as possible. No filler. Use bullet points when helpful.",
            "Custom": self.config.get("custom_prompt", ""),
        }
        return personas.get(persona, "")

    def trim_history(self, messages: list[ChatMessage], max_tokens: int = 4000) -> list[ChatMessage]:
        """Trim conversation history to fit within token limit. Rough approximation: 1 token ≈ 4 chars."""
        if not messages:
            return messages
        total_chars = sum(len(m.content) for m in messages)
        max_chars = max_tokens * 4
        if total_chars <= max_chars:
            return messages
        # Keep system prompt if present, then newest messages
        system_msgs = [m for m in messages if m.role == "system"]
        other_msgs = [m for m in messages if m.role != "system"]
        result = list(system_msgs)
        for msg in reversed(other_msgs):
            result.insert(len(system_msgs), msg)
            total_chars = sum(len(m.content) for m in result)
            if total_chars > max_chars:
                result.pop(len(system_msgs))
                break
        return result


class ImageService:
    """Image generation service."""

    def __init__(self, storage: Storage, config: ConfigService):
        self.storage = storage
        self.config = config

    def generate(
        self,
        prompt: str,
        provider_id: str = "openai",
        model: str | None = None,
        size: str | None = None,
        quality: str | None = None,
        style: str | None = None,
        output_dir: Path | None = None,
    ) -> tuple[str, Path]:
        """Generate image and return (image_id, file_path)."""
        # Import here to avoid circular dependency
        from ..providers.openai import OpenAIProvider
        
        provider = registry.get(provider_id)
        if not provider or not isinstance(provider, OpenAIProvider):
            raise ValueError("Image generation currently only supported with OpenAI provider")

        model = model or self.config.get("image_model", "gpt-image-2")
        size = size or self.config.get("image_size", "1024x1024")
        quality = quality or self.config.get("image_quality", "low")
        style = style or self.config.get("image_style", "None")

        # Build enhanced prompt
        style_prompts = {
            "Photorealistic": "ultra realistic photograph, natural lighting, sharp focus, high detail",
            "Anime": "anime illustration, clean line art, vibrant colors, studio quality",
            "Pixel art": "retro pixel art, limited palette, crisp pixels, 16-bit game style",
            "Watercolor": "soft watercolor painting, paper texture, gentle gradients",
            "3D render": "high quality 3D render, soft global illumination, subsurface scattering",
            "Logo / flat vector": "minimal flat vector logo, bold shapes, clean background",
            "Cyberpunk neon": "cyberpunk, neon lights, rainy night, cinematic, high contrast",
            "Oil painting": "classical oil painting, visible brush strokes, rich colors",
        }
        
        enhanced_prompt = prompt
        if style and style != "None" and style in style_prompts:
            enhanced_prompt = f"{prompt}, {style_prompts[style]}"

        # Generate image using OpenAI
        import base64
        response = provider.client.images.generate(
            model=model,
            prompt=enhanced_prompt,
            size=size,
            quality=quality,
            output_format="png",
            n=1,
        )
        
        image_b64 = response.data[0].b64_json
        if not image_b64:
            raise RuntimeError("No image data received")

        image_bytes = base64.b64decode(image_b64)
        
        # Save to file
        output_dir = output_dir or Path.cwd() / "data" / "images"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        from datetime import datetime
        filename = f"image_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        file_path = output_dir / filename
        file_path.write_bytes(image_bytes)

        # Store in database
        image_id = self.storage.add_image(
            prompt=prompt,
            provider=provider_id,
            model=model,
            size=size,
            quality=quality,
            style=style,
            file_path=str(file_path),
        )

        return image_id, file_path

    def list_images(self, limit: int = 100) -> list[dict]:
        return self.storage.list_images(limit)

    def delete_image(self, image_id: str) -> bool:
        img = self.storage.get_image(image_id)
        if img:
            Path(img["file_path"]).unlink(missing_ok=True)
        return self.storage.delete_image(image_id)


class ProviderService:
    """Provider management service."""

    def __init__(self, config: ConfigService):
        self.config = config
        registry.register_defaults()

    def get_provider(self, provider_id: str) -> Provider | None:
        return registry.get(provider_id)

    def get_all_providers(self) -> list[Provider]:
        return registry.get_all()

    def find_model(self, model_id: str):
        return registry.find_model(model_id)

    def add_custom_provider(self, config: dict) -> str:
        """Add a custom OpenAI-compatible provider. Returns provider_id."""
        registry.register_custom(config)
        provider_id = f"custom_{config.get('name', 'custom').lower().replace(' ', '_')}"
        return provider_id