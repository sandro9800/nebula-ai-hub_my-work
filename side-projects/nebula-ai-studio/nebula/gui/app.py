"""Nebula AI Studio - Desktop GUI."""

from __future__ import annotations

import queue
import threading
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Optional

import customtkinter as ctk
from PIL import Image

from ..core import load_env, create_services
from ..providers import Provider, ChatMessage, ChatRequest
from ..providers.registry import registry
from ..services import ConversationState

# Colors
ACCENT = "#7c5cff"
ACCENT_HOVER = "#6a49f0"
GREEN = "#2fbf9b"
RED = "#ff6b6b"
GRAY = "#6b7280"

FONT = "Segoe UI"
MONO = "Consolas"

# Personas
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

QUICK_ACTIONS = [
    ("Explain", "Explain this code step by step:\n"),
    ("Find bugs", "Find bugs in this code and suggest fixes:\n"),
    ("Optimize", "Optimize this code and explain the changes:\n"),
    ("Add comments", "Add clear comments and docstrings to this code:\n"),
    ("Write tests", "Write unit tests for this code:\n"),
    ("Summarize", "Summarize the following:\n"),
]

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


class NebulaApp(ctk.CTk):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()
        load_env()
        self.config, self.conversation, self.images, self.providers = create_services()
        
        ctk.set_appearance_mode(self.config.get("appearance", "dark"))
        ctk.set_default_color_theme("blue")

        self.title("Nebula AI Studio")
        self.geometry("1280x800")
        self.minsize(1020, 680)

        # State
        self.events: queue.Queue = queue.Queue()
        self.stop_event = threading.Event()
        self.streaming = False
        self.current_chat: Optional[ConversationState] = None
        self.pages: dict[str, ctk.CTkFrame] = {}
        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        self.current_image: Optional[ctk.CTkImage] = None
        self.gallery_refs: list = []
        self.flash_job: Optional[str] = None

        # Layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self.main = ctk.CTkFrame(self, fg_color="transparent")
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.grid_rowconfigure(0, weight=1)
        self.main.grid_columnconfigure(0, weight=1)

        self._build_chat_page()
        self._build_image_page()
        self._build_gallery_page()
        self._build_settings_page()
        self._build_status_bar()

        self.bind_all("<Control-n>", lambda _e: self.new_chat())
        self.bind_all("<Escape>", lambda _e: self.stop_stream())
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.show_page("chat")
        self.refresh_chat_list()
        chats = self.conversation.list_chats()
        if chats:
            self.load_chat(chats[0]["id"])
        else:
            self.new_chat()
        
        self.after(40, self._poll)

    # ==========================================
    # HELPERS
    # ==========================================

    @property
    def provider_id(self) -> str:
        label = self.provider_var.get()
        for pid, info in self._provider_labels.items():
            if info == label:
                return pid
        return "openai"

    def flash(self, text: str, color: str = GREEN) -> None:
        self.status.configure(text=text, text_color=color)
        if self.flash_job:
            self.after_cancel(self.flash_job)
        self.flash_job = self.after(3500, lambda: self.status.configure(text=""))

    def _persist(self) -> None:
        self.config.update(
            provider=self.provider_id,
            model=self.model_var.get().strip(),
            persona=self.persona_var.get(),
            temperature=round(self.temp_var.get(), 2),
        )

    def _on_close(self) -> None:
        self._persist()
        self.destroy()

    # ==========================================
    # SIDEBAR
    # ==========================================

    def _build_sidebar(self) -> None:
        side = ctk.CTkFrame(self, width=270, corner_radius=0)
        side.grid(row=0, column=0, sticky="nsew")
        side.grid_propagate(False)
        side.grid_rowconfigure(8, weight=1)
        side.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            side, text="Nebula AI Studio",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=ACCENT,
        ).grid(row=0, column=0, padx=18, pady=(20, 14), sticky="w")

        nav = [("chat", "Chat"), ("image", "Image Studio"),
               ("gallery", "Gallery"), ("settings", "Settings")]
        for i, (key, label) in enumerate(nav, start=1):
            btn = ctk.CTkButton(
                side, text=label, anchor="w", height=36, corner_radius=8,
                fg_color="transparent", text_color=("gray10", "gray90"),
                hover_color=("gray80", "gray25"),
                command=lambda k=key: self.show_page(k),
            )
            btn.grid(row=i, column=0, padx=12, pady=2, sticky="ew")
            self.nav_buttons[key] = btn

        ctk.CTkButton(
            side, text="+  New chat", height=38, fg_color=ACCENT,
            hover_color=ACCENT_HOVER, command=self.new_chat,
        ).grid(row=6, column=0, padx=12, pady=(16, 8), sticky="ew")

        # Chat list
        self.chat_list_frame = ctk.CTkScrollableFrame(side, label_text="Chats")
        self.chat_list_frame.grid(row=7, column=0, padx=12, pady=8, sticky="nsew")
        self.chat_list_frame.grid_columnconfigure(0, weight=1)

        self._provider_labels = {}
        providers = self.providers.get_all_providers()
        for p in providers:
            self._provider_labels[p.provider_id] = p.label

    def refresh_chat_list(self) -> None:
        for widget in self.chat_list_frame.winfo_children():
            widget.destroy()
        
        chats = self.conversation.list_chats()
        for chat in chats:
            btn = ctk.CTkButton(
                self.chat_list_frame,
                text=f"{chat['title'][:30]}" + ("..." if len(chat['title']) > 30 else ""),
                anchor="w", height=32, corner_radius=6,
                fg_color="transparent", text_color=("gray10", "gray90"),
                hover_color=("gray80", "gray25"),
                command=lambda cid=chat['id']: self.load_chat(cid),
            )
            btn.pack(fill="x", padx=4, pady=2)

    def show_page(self, key: str) -> None:
        for k, page in self.pages.items():
            page.grid_remove()
        self.pages[key].grid(row=0, column=0, sticky="nsew")
        
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(fg_color=("gray80", "gray25"))
            else:
                btn.configure(fg_color="transparent")

    # ==========================================
    # CHAT PAGE
    # ==========================================

    def _build_chat_page(self) -> None:
        page = ctk.CTkFrame(self.main, fg_color="transparent")
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_rowconfigure(1, weight=1)
        page.grid_columnconfigure(0, weight=1)
        self.pages["chat"] = page

        # Toolbar
        toolbar = ctk.CTkFrame(page, height=50, corner_radius=0)
        toolbar.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        toolbar.grid_columnconfigure(3, weight=1)

        providers = self.providers.get_all_providers()
        provider_labels = [p.label for p in providers]
        self.provider_var = ctk.StringVar(value=self._provider_labels.get(self.config.get("provider"), provider_labels[0]))
        ctk.CTkOptionMenu(
            toolbar, values=provider_labels, variable=self.provider_var,
            width=140, command=lambda _: self._on_provider_change(),
        ).grid(row=0, column=0, padx=8, pady=8)

        self.model_var = ctk.StringVar(value=self.config.get("model", ""))
        self.model_combo = ctk.CTkComboBox(
            toolbar, variable=self.model_var, width=200,
            values=[m.id for p in providers for m in p.list_models()],
        )
        self.model_combo.grid(row=0, column=1, padx=8, pady=8)

        self.persona_var = ctk.StringVar(value=self.config.get("persona", "Coder"))
        ctk.CTkOptionMenu(
            toolbar, values=list(PERSONAS.keys()), variable=self.persona_var,
            width=140, command=lambda _: self._on_persona_change(),
        ).grid(row=0, column=2, padx=8, pady=8)

        self.temp_var = ctk.DoubleVar(value=self.config.get("temperature", 0.7))
        ctk.CTkSlider(
            toolbar, from_=0.0, to=1.5, variable=self.temp_var,
            width=120, number_of_steps=15,
        ).grid(row=0, column=3, padx=8, pady=8, sticky="e")

        # Chat display
        self.chat_display = ctk.CTkTextbox(
            page, font=ctk.CTkFont(family=FONT, size=13),
            wrap="word", corner_radius=8,
        )
        self.chat_display.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.chat_display.configure(state="disabled")
        self._setup_tags()

        # Input area
        input_frame = ctk.CTkFrame(page, height=100, corner_radius=0)
        input_frame.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 8))
        input_frame.grid_columnconfigure(0, weight=1)

        self.input_text = ctk.CTkTextbox(
            input_frame, height=80, font=ctk.CTkFont(family=FONT, size=13),
            wrap="word", corner_radius=8,
        )
        self.input_text.grid(row=0, column=0, sticky="ew", padx=(8, 4), pady=8)

        btn_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        btn_frame.grid(row=0, column=1, padx=(0, 8), pady=8, sticky="ns")

        ctk.CTkButton(btn_frame, text="Send (Enter)", height=36, fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, command=self.send_message).pack(fill="x", pady=2)
        ctk.CTkButton(btn_frame, text="Stop (Esc)", height=36, fg_color=RED,
                      hover_color="#e05555", command=self.stop_stream).pack(fill="x", pady=2)
        ctk.CTkButton(btn_frame, text="Regenerate", height=36, command=self.regenerate).pack(fill="x", pady=2)

        # Quick actions
        qa_frame = ctk.CTkFrame(page, corner_radius=0)
        qa_frame.grid(row=3, column=0, sticky="ew", padx=8, pady=(0, 8))
        ctk.CTkLabel(qa_frame, text="Quick actions:", font=ctk.CTkFont(size=11)).pack(side="left", padx=8)
        for label, prompt in QUICK_ACTIONS:
            ctk.CTkButton(
                qa_frame, text=label, width=80, height=28,
                command=lambda p=prompt: self._insert_quick_action(p),
            ).pack(side="left", padx=4, pady=4)

        self.input_text.bind("<Return>", self._on_enter)
        self.input_text.bind("<Shift-Return>", lambda e: None)

    def _setup_tags(self) -> None:
        self.chat_display.tag_config("user", foreground=ACCENT)
        self.chat_display.tag_config("assistant", foreground=GREEN)
        self.chat_display.tag_config("system", foreground=GRAY)
        self.chat_display.tag_config("code", font=ctk.CTkFont(family=MONO, size=12), background=("gray90", "gray20"))
        self.chat_display.tag_config("bold", font=ctk.CTkFont(family=FONT, size=13, weight="bold"))
        self.chat_display.tag_config("heading", font=ctk.CTkFont(family=FONT, size=16, weight="bold"), foreground=ACCENT)

    def _on_provider_change(self) -> None:
        provider = self.providers.get_provider(self.provider_id)
        if provider:
            models = [m.id for m in provider.list_models()]
            self.model_combo.configure(values=models)
            if models:
                self.model_var.set(models[0])

    def _on_persona_change(self) -> None:
        if self.current_chat and self.persona_var.get() != self.current_chat.persona:
            self.current_chat.persona = self.persona_var.get()
            self.current_chat.system_prompt = PERSONAS.get(self.persona_var.get(), "")
            self.flash("Persona updated")

    def _on_enter(self, event) -> str:
        if not (event.state & 0x1):  # No Shift
            self.send_message()
            return "break"
        return None

    def _insert_quick_action(self, prompt: str) -> None:
        current = self.input_text.get("1.0", "end-1c")
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", current + prompt)

    def new_chat(self) -> None:
        self.current_chat = self.conversation.new_chat()
        self._update_ui_from_chat()
        self.chat_display.configure(state="normal")
        self.chat_display.delete("1.0", "end")
        self.chat_display.configure(state="disabled")
        self.refresh_chat_list()
        self.flash("New chat started")

    def load_chat(self, chat_id: str) -> None:
        state = self.conversation.load_chat(chat_id)
        if state:
            self.current_chat = state
            self._update_ui_from_chat()
            self._render_chat()
            self.flash(f"Loaded: {state.chat_id[:8]}")

    def _update_ui_from_chat(self) -> None:
        if not self.current_chat:
            return
        self.provider_var.set(self._provider_labels.get(self.current_chat.provider_id, ""))
        self._on_provider_change()
        self.model_var.set(self.current_chat.model)
        self.persona_var.set(self.current_chat.persona)
        self.temp_var.set(self.current_chat.temperature)

    def _render_chat(self) -> None:
        self.chat_display.configure(state="normal")
        self.chat_display.delete("1.0", "end")
        if self.current_chat:
            for msg in self.current_chat.messages:
                self._append_message(msg.role, msg.content)
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

    def _append_message(self, role: str, content: str) -> None:
        self.chat_display.configure(state="normal")
        prefix = "You: " if role == "user" else "Assistant: " if role == "assistant" else "System: "
        tag = role if role in ("user", "assistant", "system") else "assistant"
        
        self.chat_display.insert("end", prefix, tag)
        self._render_markdown(content)
        self.chat_display.insert("end", "\n\n")
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

    def _render_markdown(self, text: str) -> None:
        """Simple markdown rendering for chat display."""
        import re
        # Split by code blocks
        parts = re.split(r'(```[\w+-]*\n.*?```)', text, flags=re.DOTALL)
        for part in parts:
            if part.startswith("```"):
                lang = part[3:part.find("\n")].strip()
                code = part[part.find("\n")+1:-3]
                self.chat_display.insert("end", f"\n{code}\n", "code")
            else:
                # Simple inline formatting
                lines = part.split("\n")
                for i, line in enumerate(lines):
                    if line.startswith("# "):
                        self.chat_display.insert("end", line[2:] + "\n", "heading")
                    elif line.startswith("## "):
                        self.chat_display.insert("end", line[3:] + "\n", "heading")
                    elif line.startswith("### "):
                        self.chat_display.insert("end", line[4:] + "\n", "heading")
                    else:
                        # Bold and inline code
                        self._render_inline(line)
                        if i < len(lines) - 1:
                            self.chat_display.insert("end", "\n")

    def _render_inline(self, text: str) -> None:
        import re
        # Split by **bold** and `code`
        parts = re.split(r'(\*\*[^*]+\*\*|`[^`]+`)', text)
        for part in parts:
            if part.startswith("**") and part.endswith("**"):
                self.chat_display.insert("end", part[2:-2], "bold")
            elif part.startswith("`") and part.endswith("`"):
                self.chat_display.insert("end", part[1:-1], "code")
            else:
                self.chat_display.insert("end", part)

    def send_message(self) -> None:
        text = self.input_text.get("1.0", "end-1c").strip()
        if not text or self.streaming:
            return
        
        self.input_text.delete("1.0", "end")
        self._append_message("user", text)
        self.current_chat.messages.append(ChatMessage(role="user", content=text))
        
        self.streaming = True
        self.stop_event.clear()
        threading.Thread(target=self._stream_worker, daemon=True).start()

    def _stream_worker(self) -> None:
        provider = self.providers.get_provider(self.current_chat.provider_id)
        if not provider:
            self.events.put(("error", "Provider not found"))
            return

        request = ChatRequest(
            messages=self.current_chat.messages,
            model=self.current_chat.model,
            temperature=self.current_chat.temperature,
            max_tokens=self.current_chat.max_tokens,
            system_prompt=self.current_chat.system_prompt,
        )

        buf = []
        try:
            for chunk in provider.stream_chat(request):
                if self.stop_event.is_set():
                    break
                buf.append(chunk)
                self.events.put(("chunk", chunk))
            if not self.stop_event.is_set():
                full = "".join(buf)
                self.current_chat.messages.append(ChatMessage(role="assistant", content=full))
                self.conversation.save_chat(self.current_chat)
                self.events.put(("done", full))
        except Exception as e:
            self.events.put(("error", str(e)))

    def stop_stream(self) -> None:
        if self.streaming:
            self.stop_event.set()
            self.streaming = False
            self.flash("Streaming stopped", RED)

    def regenerate(self) -> None:
        if not self.current_chat or not self.current_chat.messages:
            return
        # Remove last assistant message
        if self.current_chat.messages and self.current_chat.messages[-1].role == "assistant":
            self.current_chat.messages.pop()
        # Re-send last user message
        for msg in reversed(self.current_chat.messages):
            if msg.role == "user":
                self.input_text.delete("1.0", "end")
                self.input_text.insert("1.0", msg.content)
                self.send_message()
                break

    # ==========================================
    # IMAGE PAGE
    # ==========================================

    def _build_image_page(self) -> None:
        page = ctk.CTkFrame(self.main, fg_color="transparent")
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)
        self.pages["image"] = page

        # Controls
        controls = ctk.CTkFrame(page, corner_radius=0)
        controls.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        controls.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(controls, text="Prompt:").grid(row=0, column=0, padx=8, pady=8, sticky="w")
        self.image_prompt = ctk.CTkEntry(controls, placeholder_text="Describe your image...")
        self.image_prompt.grid(row=0, column=1, padx=8, pady=8, sticky="ew")
        self.image_prompt.bind("<Return>", lambda e: self.generate_image())

        ctk.CTkButton(controls, text="Generate", height=36, fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, command=self.generate_image).grid(row=0, column=2, padx=8, pady=8)

        # Options
        opts = ctk.CTkFrame(page, corner_radius=0)
        opts.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        opts.grid_columnconfigure(0, weight=1)
        opts.grid_rowconfigure(1, weight=1)

        opt_row = ctk.CTkFrame(opts, fg_color="transparent")
        opt_row.grid(row=0, column=0, sticky="ew", pady=4)

        ctk.CTkLabel(opt_row, text="Size:").pack(side="left", padx=4)
        self.img_size_var = ctk.StringVar(value=self.config.get("image_size", "1024x1024"))
        ctk.CTkOptionMenu(opt_row, values=IMAGE_SIZES, variable=self.img_size_var, width=120).pack(side="left", padx=4)

        ctk.CTkLabel(opt_row, text="Quality:").pack(side="left", padx=4)
        self.img_quality_var = ctk.StringVar(value=self.config.get("image_quality", "low"))
        ctk.CTkOptionMenu(opt_row, values=IMAGE_QUALITIES, variable=self.img_quality_var, width=100).pack(side="left", padx=4)

        ctk.CTkLabel(opt_row, text="Style:").pack(side="left", padx=4)
        self.img_style_var = ctk.StringVar(value=self.config.get("image_style", "None"))
        ctk.CTkOptionMenu(opt_row, values=list(IMAGE_STYLES.keys()), variable=self.img_style_var, width=160).pack(side="left", padx=4)

        ctk.CTkButton(opt_row, text="Surprise me!", width=100, command=self._surprise_prompt).pack(side="right", padx=8)

        # Preview
        self.image_preview = ctk.CTkLabel(opts, text="No image generated yet", font=ctk.CTkFont(size=14))
        self.image_preview.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)

    def _surprise_prompt(self) -> None:
        import random
        prompts = [
            "A tiny astronaut fox planting a flag on a giant glowing mushroom",
            "A cozy library inside an enormous hollow tree, warm lantern light",
            "A robot barista serving coffee on a floating island in the clouds",
            "An ancient lighthouse on a cliff during a thunderstorm, waves crashing",
            "A neon-lit street market in a futuristic Tbilisi at night",
            "A dragon made of crystal sleeping on a snowy mountain peak",
            "A steampunk train crossing a bridge above a sea of clouds",
            "A friendly giant reading a book to forest animals at sunset",
        ]
        self.image_prompt.delete(0, "end")
        self.image_prompt.insert(0, random.choice(prompts))

    def generate_image(self) -> None:
        prompt = self.image_prompt.get().strip()
        if not prompt:
            self.flash("Enter a prompt", RED)
            return

        self.flash("Generating image...")
        threading.Thread(target=self._generate_image_worker, args=(prompt,), daemon=True).start()

    def _generate_image_worker(self, prompt: str) -> None:
        try:
            image_id, file_path = self.images.generate(
                prompt=prompt,
                provider_id="openai",
                size=self.img_size_var.get(),
                quality=self.img_quality_var.get(),
                style=self.img_style_var.get(),
            )
            self.events.put(("image_done", (image_id, file_path, prompt)))
        except Exception as e:
            self.events.put(("error", str(e)))

    # ==========================================
    # GALLERY PAGE
    # ==========================================

    def _build_gallery_page(self) -> None:
        page = ctk.CTkFrame(self.main, fg_color="transparent")
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)
        self.pages["gallery"] = page

        header = ctk.CTkFrame(page, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ctk.CTkLabel(header, text="Generated Images", font=ctk.CTkFont(size=18, weight="bold")).pack(side="left", padx=8)
        ctk.CTkButton(header, text="Refresh", width=80, command=self.refresh_gallery).pack(side="right", padx=8)

        self.gallery_frame = ctk.CTkScrollableFrame(page, corner_radius=8)
        self.gallery_frame.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.gallery_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self.refresh_gallery()

    def refresh_gallery(self) -> None:
        for widget in self.gallery_frame.winfo_children():
            widget.destroy()
        self.gallery_refs.clear()

        images = self.images.list_images(50)
        for i, img in enumerate(images):
            row, col = divmod(i, 3)
            self._add_gallery_item(img, row, col)

    def _add_gallery_item(self, img: dict, row: int, col: int) -> None:
        frame = ctk.CTkFrame(self.gallery_frame, corner_radius=8)
        frame.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

        try:
            pil_img = Image.open(img["file_path"])
            pil_img.thumbnail((200, 200))
            ctk_img = ctk.CTkImage(pil_img, size=(200, 200))
            self.gallery_refs.append(ctk_img)
            lbl = ctk.CTkLabel(frame, image=ctk_img, text="")
            lbl.pack(padx=8, pady=8)
        except Exception:
            ctk.CTkLabel(frame, text="[Image not found]", width=200, height=200).pack(padx=8, pady=8)

        ctk.CTkLabel(frame, text=img["prompt"][:50] + "...", wraplength=180).pack(padx=8, pady=(0, 4))
        ctk.CTkLabel(frame, text=f"{img['model']} • {img['size']} • {img['quality']}", font=ctk.CTkFont(size=11), text_color=GRAY).pack(padx=8, pady=(0, 8))

        btn_frame = ctk.CTkFrame(frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=8, pady=(0, 8))
        ctk.CTkButton(btn_frame, text="Delete", width=60, fg_color=RED, hover_color="#e05555",
                      command=lambda iid=img["id"]: self._delete_image(iid)).pack(side="right", padx=4)

    def _delete_image(self, image_id: str) -> None:
        if messagebox.askyesno("Delete Image", "Delete this image permanently?"):
            if self.images.delete_image(image_id):
                self.refresh_gallery()
                self.flash("Image deleted")

    # ==========================================
    # SETTINGS PAGE
    # ==========================================

    def _build_settings_page(self) -> None:
        page = ctk.CTkFrame(self.main, fg_color="transparent")
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_columnconfigure(0, weight=1)
        self.pages["settings"] = page

        scroll = ctk.CTkScrollableFrame(page, corner_radius=0)
        scroll.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        scroll.grid_columnconfigure(0, weight=1)

        # API Keys
        ctk.CTkLabel(scroll, text="API Keys", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, sticky="w", pady=(0, 8))

        self.api_entries = {}
        for provider in self.providers.get_all_providers():
            row_frame = ctk.CTkFrame(scroll, fg_color="transparent")
            row_frame.grid(row=len(self.api_entries)+1, column=0, sticky="ew", pady=4)
            row_frame.grid_columnconfigure(1, weight=1)
            
            ctk.CTkLabel(row_frame, text=f"{provider.label}:", width=140).grid(row=0, column=0, padx=8)
            entry = ctk.CTkEntry(row_frame, show="*", placeholder_text="Enter API key")
            entry.grid(row=0, column=1, padx=8, sticky="ew")
            entry.insert(0, os.getenv(f"{provider.provider_id.upper()}_API_KEY", ""))
            self.api_entries[provider.provider_id] = entry
            
            ctk.CTkButton(row_frame, text="Save", width=60,
                          command=lambda pid=provider.provider_id: self._save_api_key(pid)).grid(row=0, column=2, padx=8)

        # Custom provider
        ctk.CTkLabel(scroll, text="Custom OpenAI-Compatible Provider", font=ctk.CTkFont(size=16, weight="bold")).grid(row=10, column=0, sticky="w", pady=(16, 8))
        
        custom_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        custom_frame.grid(row=11, column=0, sticky="ew", pady=4)
        custom_frame.grid_columnconfigure(1, weight=1)
        
        self.custom_name = ctk.CTkEntry(custom_frame, placeholder_text="Provider name")
        self.custom_name.grid(row=0, column=1, padx=8, sticky="ew")
        ctk.CTkLabel(custom_frame, text="Name:").grid(row=0, column=0, padx=8)
        
        self.custom_url = ctk.CTkEntry(custom_frame, placeholder_text="https://api.example.com/v1")
        self.custom_url.grid(row=1, column=1, padx=8, sticky="ew", pady=4)
        ctk.CTkLabel(custom_frame, text="Base URL:").grid(row=1, column=0, padx=8)
        
        self.custom_key = ctk.CTkEntry(custom_frame, show="*", placeholder_text="API key")
        self.custom_key.grid(row=2, column=1, padx=8, sticky="ew")
        ctk.CTkLabel(custom_frame, text="API Key:").grid(row=2, column=0, padx=8)
        
        ctk.CTkButton(scroll, text="Add Custom Provider", command=self._add_custom_provider).grid(row=12, column=0, pady=8)

        # Appearance
        ctk.CTkLabel(scroll, text="Appearance", font=ctk.CTkFont(size=16, weight="bold")).grid(row=20, column=0, sticky="w", pady=(16, 8))
        
        app_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        app_frame.grid(row=21, column=0, sticky="ew", pady=4)
        
        self.appearance_var = ctk.StringVar(value=self.config.get("appearance", "dark"))
        ctk.CTkOptionMenu(app_frame, values=["dark", "light", "system"], variable=self.appearance_var,
                          command=self._on_appearance_change).pack(side="left", padx=8)
        ctk.CTkLabel(app_frame, text="Theme:").pack(side="left", padx=8)

        # Max tokens
        token_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        token_frame.grid(row=22, column=0, sticky="ew", pady=4)
        
        self.max_tokens_var = ctk.IntVar(value=self.config.get("max_tokens", 2048))
        ctk.CTkSlider(token_frame, from_=512, to=32768, variable=self.max_tokens_var,
                      number_of_steps=32).pack(side="left", fill="x", expand=True, padx=8)
        ctk.CTkLabel(token_frame, text=f"Max tokens: {self.max_tokens_var.get()}").pack(side="left", padx=8)

    def _save_api_key(self, provider_id: str) -> None:
        key = self.api_entries[provider_id].get().strip()
        env_var = f"{provider_id.upper()}_API_KEY"
        os.environ[env_var] = key
        # Update .env file
        self._update_env_file(env_var, key)
        # Recreate provider
        registry.register_defaults()
        self.flash(f"{provider_id} key saved")

    def _update_env_file(self, key: str, value: str) -> None:
        lines = []
        if ENV_FILE.exists():
            lines = ENV_FILE.read_text().splitlines()
        # Update or add
        found = False
        for i, line in enumerate(lines):
            if line.startswith(f"{key}="):
                lines[i] = f"{key}={value}"
                found = True
                break
        if not found:
            lines.append(f"{key}={value}")
        ENV_FILE.write_text("\n".join(lines) + "\n")

    def _add_custom_provider(self) -> None:
        name = self.custom_name.get().strip()
        url = self.custom_url.get().strip()
        key = self.custom_key.get().strip()
        if not name or not url:
            self.flash("Name and URL required", RED)
            return
        
        try:
            provider_id = self.providers.add_custom_provider({
                "name": name,
                "base_url": url,
                "api_key": key,
            })
            # Add to UI
            entry = ctk.CTkEntry(self.api_entries[list(self.api_entries.keys())[0]].master.master, show="*")
            # Refresh providers
            self._refresh_provider_ui()
            self.flash(f"Added custom provider: {name}")
        except Exception as e:
            self.flash(f"Error: {e}", RED)

    def _refresh_provider_ui(self) -> None:
        # Rebuild provider dropdown
        providers = self.providers.get_all_providers()
        labels = [p.label for p in providers]
        # Would need to recreate OptionMenu - simplified for now
        pass

    def _on_appearance_change(self, value: str) -> None:
        ctk.set_appearance_mode(value)
        self.config.set("appearance", value)

    # ==========================================
    # STATUS BAR
    # ==========================================

    def _build_status_bar(self) -> None:
        self.status = ctk.CTkLabel(self, text="", height=24, anchor="w", font=ctk.CTkFont(size=11))
        self.status.grid(row=1, column=0, columnspan=2, sticky="ew", padx=8, pady=(0, 4))

    # ==========================================
    # EVENT LOOP
    # ==========================================

    def _poll(self) -> None:
        try:
            while True:
                event_type, data = self.events.get_nowait()
                if event_type == "chunk":
                    self._handle_chunk(data)
                elif event_type == "done":
                    self._handle_done(data)
                elif event_type == "error":
                    self._handle_error(data)
                elif event_type == "image_done":
                    self._handle_image_done(data)
        except queue.Empty:
            pass
        self.after(40, self._poll)

    def _handle_chunk(self, chunk: str) -> None:
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", chunk)
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

    def _handle_done(self, full: str) -> None:
        self.streaming = False
        self.flash("Response complete")

    def _handle_error(self, error: str) -> None:
        self.streaming = False
        self.flash(f"Error: {error}", RED)
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", f"\n[Error: {error}]\n", "system")
        self.chat_display.configure(state="disabled")

    def _handle_image_done(self, data: tuple) -> None:
        image_id, file_path, prompt = data
        self.flash("Image generated!")
        self._show_image_preview(file_path)
        self.refresh_gallery()

    def _show_image_preview(self, file_path: Path) -> None:
        try:
            pil_img = Image.open(file_path)
            pil_img.thumbnail((400, 400))
            ctk_img = ctk.CTkImage(pil_img, size=pil_img.size)
            self.current_image = ctk_img
            self.image_preview.configure(image=ctk_img, text="")
        except Exception as e:
            self.flash(f"Preview error: {e}", RED)


def main() -> None:
    app = NebulaApp()
    app.mainloop()


if __name__ == "__main__":
    main()