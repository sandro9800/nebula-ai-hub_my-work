"""Core logic for Nebula AI Studio. No GUI imports, so it is easy to test."""
from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import sys
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Iterator

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"
CHATS_DIR = DATA_DIR / "chats"
IMAGES_DIR = DATA_DIR / "images"
SETTINGS_FILE = DATA_DIR / "settings.json"
ENV_FILE = APP_DIR / ".env"

for _folder in (CHATS_DIR, IMAGES_DIR):
    _folder.mkdir(parents=True, exist_ok=True)


# ==========================================
# PROVIDERS, PERSONAS, IMAGE PRESETS
# ==========================================

PROVIDERS = {
    "openai": {
        "label": "OpenAI",
        "env": "OPENAI_API_KEY",
        "base_url": None,
        "models": ["gpt-5-nano", "gpt-5-mini", "gpt-4.1-mini"],
    },
    "nvidia": {
        "label": "NVIDIA",
        "env": "NVIDIA_API_KEY",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "models": ["nvidia/nemotron-3.5-bolt-e4b", "moonshotai/kimi-k3.1-pro"],
    },
    "gemini": {
        "label": "Google Gemini",
        "env": "GEMINI_API_KEY",
        "base_url": None,
        "models": ["gemini-3.8-flash"],
    },
}

PERSONAS = {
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
    "Custom": "",
}

IMAGE_STYLES = {
    "None": "",
    "Photorealistic": "ultra realistic photograph, natural lighting, sharp focus, high detail",
    "Anime": "anime illustration, clean line art, vibrant colors, studio quality",
    "Pixel art": "retro pixel art, limited palette, crisp pixels, 16-bit game style",
    "Watercolor": "soft watercolor painting, paper texture, gentle gradients",
    "3D render": "high quality 3D render, soft global illumination, subsurface scattering",
    "Logo / flat vector": "minimal flat vector logo, bold shapes, clean background",
    "Cyberpunk neon": "cyberpunk, neon lights, rainy night, cinematic, high contrast",
    "Oil painting": "classical oil painting, visible brush strokes, rich colors",
}

IMAGE_SIZES = ["1024x1024", "1536x1024", "1024x1536"]
IMAGE_QUALITIES = ["low", "medium", "high"]

SURPRISE_PROMPTS = [
    "A tiny astronaut fox planting a flag on a giant glowing mushroom",
    "A cozy library inside an enormous hollow tree, warm lantern light",
    "A robot barista serving coffee on a floating island in the clouds",
    "An ancient lighthouse on a cliff during a thunderstorm, waves crashing",
    "A neon-lit street market in a futuristic Tbilisi at night",
    "A dragon made of crystal sleeping on a snowy mountain peak",
    "A steampunk train crossing a bridge above a sea of clouds",
    "A friendly giant reading a book to forest animals at sunset",
]

ENHANCER_SYSTEM = (
    "You are an expert prompt engineer for text-to-image models. Rewrite the "
    "user's idea into ONE vivid, detailed prompt covering subject, setting, "
    "lighting, composition, mood and medium. Return ONLY the prompt, with no "
    "quotes and no commentary. Maximum 90 words."
)

DEFAULT_SETTINGS = {
    "provider": "nvidia",
    "model": PROVIDERS["nvidia"]["models"][0],
    "persona": "Coder",
    "custom_prompt": "",
    "temperature": 0.7,
    "max_tokens": 2048,
    "appearance": "dark",
    "image_model": "gpt-image-2",
    "image_size": "1024x1024",
    "image_quality": "low",
    "image_style": "None",
}


class MissingKeyError(Exception):
    pass


# ==========================================
# SETTINGS AND KEYS
# ==========================================

def load_env() -> None:
    load_dotenv(ENV_FILE, override=True)


def get_key(provider: str) -> str:
    return os.getenv(PROVIDERS[provider]["env"], "").strip()


def available_provider() -> str | None:
    for pid in PROVIDERS:
        if get_key(pid):
            return pid
    return None


def save_keys(keys: dict[str, str]) -> None:
    """Write API keys into .env (keeps unrelated lines)."""
    lines = ENV_FILE.read_text("utf-8").splitlines() if ENV_FILE.exists() else []
    wanted = {PROVIDERS[pid]["env"]: value.strip() for pid, value in keys.items()}
    seen = set()
    out = []
    for line in lines:
        name = line.split("=", 1)[0].strip()
        if name in wanted:
            out.append(f"{name}={wanted[name]}")
            seen.add(name)
        else:
            out.append(line)
    for name, value in wanted.items():
        if name not in seen:
            out.append(f"{name}={value}")
    ENV_FILE.write_text("\n".join(out) + "\n", "utf-8")


def load_settings() -> dict:
    settings = dict(DEFAULT_SETTINGS)
    if SETTINGS_FILE.exists():
        try:
            settings.update(json.loads(SETTINGS_FILE.read_text("utf-8")))
        except (json.JSONDecodeError, OSError):
            pass
    if settings["provider"] not in PROVIDERS:
        settings["provider"] = DEFAULT_SETTINGS["provider"]
    return settings


def save_settings(settings: dict) -> None:
    SETTINGS_FILE.write_text(json.dumps(settings, indent=2), "utf-8")


# ==========================================
# CHAT STORAGE
# ==========================================

def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def new_chat(provider: str, model: str, persona: str) -> dict:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return {
        "id": f"{stamp}_{uuid.uuid4().hex[:6]}",
        "title": "New chat",
        "created": _now(),
        "updated": _now(),
        "provider": provider,
        "model": model,
        "persona": persona,
        "messages": [],
    }


def save_chat(chat: dict) -> None:
    chat["updated"] = _now()
    path = CHATS_DIR / f"{chat['id']}.json"
    path.write_text(json.dumps(chat, ensure_ascii=False, indent=2), "utf-8")


def load_chat(chat_id: str) -> dict | None:
    path = CHATS_DIR / f"{chat_id}.json"
    try:
        return json.loads(path.read_text("utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def list_chats(query: str = "") -> list[dict]:
    chats = []
    for path in CHATS_DIR.glob("*.json"):
        try:
            chat = json.loads(path.read_text("utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if query:
            q = query.lower()
            body = " ".join(m.get("content", "") for m in chat.get("messages", []))
            if q not in chat.get("title", "").lower() and q not in body.lower():
                continue
        chats.append(chat)
    chats.sort(key=lambda c: c.get("updated", ""), reverse=True)
    return chats


def delete_chat(chat_id: str) -> None:
    (CHATS_DIR / f"{chat_id}.json").unlink(missing_ok=True)


def auto_title(text: str) -> str:
    line = " ".join(text.strip().split())
    return (line[:42] + "...") if len(line) > 45 else (line or "New chat")


def trim_history(messages: list[dict], limit: int = 30) -> list[dict]:
    trimmed = messages[-limit:]
    while trimmed and trimmed[0]["role"] != "user":
        trimmed = trimmed[1:]
    return trimmed


def est_tokens(messages: list[dict]) -> int:
    return sum(len(m.get("content", "")) for m in messages) // 4


def chat_to_markdown(chat: dict) -> str:
    lines = [
        f"# {chat.get('title', 'Chat')}",
        "",
        f"*{chat.get('provider', '')} / {chat.get('model', '')} - {chat.get('updated', '')}*",
        "",
    ]
    for m in chat.get("messages", []):
        who = "You" if m["role"] == "user" else "Assistant"
        lines += [f"### {who}", "", m["content"], ""]
    return "\n".join(lines)


def last_code_block(messages: list[dict]) -> str | None:
    for m in reversed(messages):
        if m["role"] != "assistant":
            continue
        blocks = re.findall(r"```[\w+-]*\n?(.*?)```", m["content"], re.S)
        if blocks:
            return blocks[-1].strip("\n")
    return None


# ==========================================
# CHAT STREAMING
# ==========================================

def friendly_error(exc: Exception) -> str:
    msg = str(exc)
    low = msg.lower()
    if isinstance(exc, MissingKeyError):
        return msg
    if "401" in msg or "invalid api key" in low or "incorrect api key" in low:
        return "Authentication failed. Check your API key in Settings."
    if "429" in msg or "quota" in low or "rate limit" in low:
        return "Rate limit or quota reached. Check your billing and usage limits."
    if "404" in msg or ("model" in low and "not found" in low):
        return "Model not found. Check the model name or pick another one."
    if "safety" in low or "content_policy" in low or "moderation" in low:
        return "Blocked by the safety system. Try rephrasing your request."
    if "timeout" in low or "connection" in low:
        return "Network problem. Check your connection and try again."
    return msg[:400]


def _openai_kwargs(provider: str, model: str, temperature: float, max_tokens: int) -> dict:
    if provider == "openai":
        kwargs = {"max_completion_tokens": max_tokens}
        if not re.match(r"^(gpt-5|o\d)", model):
            kwargs["temperature"] = temperature
        return kwargs
    return {"max_tokens": max_tokens, "temperature": temperature}


def stream_chat(
    provider: str,
    model: str,
    messages: list[dict],
    system_prompt: str,
    temperature: float,
    max_tokens: int,
    stop_event: threading.Event,
) -> Iterator[str]:
    key = get_key(provider)
    if not key:
        label = PROVIDERS[provider]["label"]
        raise MissingKeyError(f"No API key for {label}. Add it in Settings.")

    if provider == "gemini":
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise RuntimeError("Install google-genai: pip install google-genai") from exc

        client = genai.Client(api_key=key)
        contents = [
            types.Content(
                role="user" if m["role"] == "user" else "model",
                parts=[types.Part(text=m["content"])],
            )
            for m in messages
        ]
        config = types.GenerateContentConfig(
            system_instruction=system_prompt or None,
            temperature=temperature,
            max_output_tokens=max_tokens,
        )
        for chunk in client.models.generate_content_stream(
            model=model, contents=contents, config=config
        ):
            if stop_event.is_set():
                break
            if chunk.text:
                yield chunk.text
        return

    from openai import OpenAI

    client = OpenAI(api_key=key, base_url=PROVIDERS[provider]["base_url"])
    payload = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + messages
    stream = client.chat.completions.create(
        model=model,
        messages=payload,
        stream=True,
        **_openai_kwargs(provider, model, temperature, max_tokens),
    )
    try:
        for chunk in stream:
            if stop_event.is_set():
                break
            if not chunk.choices:
                continue
            piece = chunk.choices[0].delta.content
            if piece:
                yield piece
    finally:
        client.close()


def enhance_prompt(provider: str, model: str, idea: str) -> str:
    parts = stream_chat(
        provider, model, [{"role": "user", "content": idea}],
        ENHANCER_SYSTEM, 0.8, 1500, threading.Event(),
    )
    return "".join(parts).strip().strip('"')


# ==========================================
# IMAGES
# ==========================================

def generate_image(prompt: str, style: str, size: str, quality: str, model: str) -> dict:
    key = get_key("openai")
    if not key:
        raise MissingKeyError("Image generation needs an OpenAI key. Add it in Settings.")

    from openai import OpenAI

    flavor = IMAGE_STYLES.get(style, "")
    full_prompt = f"{prompt}. Style: {flavor}" if flavor else prompt

    client = OpenAI(api_key=key)
    try:
        response = client.images.generate(
            model=model, prompt=full_prompt, size=size,
            quality=quality, output_format="png", n=1,
        )
    finally:
        client.close()

    data = response.data[0].b64_json
    if not data:
        raise RuntimeError("No image data received.")

    stem = "img_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    path = IMAGES_DIR / f"{stem}.png"
    path.write_bytes(base64.b64decode(data))
    meta = {
        "prompt": prompt, "style": style, "size": size, "quality": quality,
        "model": model, "created": _now(),
    }
    (IMAGES_DIR / f"{stem}.json").write_text(json.dumps(meta, indent=2), "utf-8")
    meta["path"] = str(path)
    return meta


def list_images() -> list[dict]:
    items = []
    for path in sorted(IMAGES_DIR.glob("*.png"), reverse=True):
        meta = {"prompt": "", "style": "None", "size": "", "quality": "", "created": ""}
        sidecar = path.with_suffix(".json")
        if sidecar.exists():
            try:
                meta.update(json.loads(sidecar.read_text("utf-8")))
            except (OSError, json.JSONDecodeError):
                pass
        meta["path"] = str(path)
        items.append(meta)
    return items


def delete_image(path: str) -> None:
    p = Path(path)
    p.unlink(missing_ok=True)
    p.with_suffix(".json").unlink(missing_ok=True)


# ==========================================
# MISC
# ==========================================

def usage_stats() -> dict:
    chats = list_chats()
    return {
        "chats": len(chats),
        "messages": sum(len(c.get("messages", [])) for c in chats),
        "images": len(list(IMAGES_DIR.glob("*.png"))),
    }


def open_path(path) -> None:
    path = str(path)
    if sys.platform.startswith("win"):
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])
