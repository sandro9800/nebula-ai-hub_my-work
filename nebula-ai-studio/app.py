"""Nebula AI Studio - desktop GUI for multi-provider chat and image generation."""
from __future__ import annotations

import queue
import random
import re
import shutil
import threading
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image

import core

ACCENT = "#7c5cff"
ACCENT_HOVER = "#6a49f0"
GREEN = "#2fbf9b"
RED = "#ff6b6b"
GRAY = "#6b7280"

FONT = "Segoe UI"
MONO = "Consolas"

FENCE = re.compile(r"```([\w+-]*)\n?(.*?)(?:```|\Z)", re.S)
INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`\n]+`)")

QUICK_ACTIONS = [
    ("Explain", "Explain this code step by step:\n"),
    ("Find bugs", "Find bugs in this code and suggest fixes:\n"),
    ("Optimize", "Optimize this code and explain the changes:\n"),
    ("Add comments", "Add clear comments and docstrings to this code:\n"),
    ("Write tests", "Write unit tests for this code:\n"),
    ("Summarize", "Summarize the following:\n"),
]


class App(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        core.load_env()
        self.settings = core.load_settings()
        ctk.set_appearance_mode(self.settings["appearance"])
        ctk.set_default_color_theme("blue")

        self.title("Nebula AI Studio")
        self.geometry("1280x800")
        self.minsize(1020, 680)

        self.events: queue.Queue = queue.Queue()
        self.stop_event = threading.Event()
        self.streaming = False
        self.buf: list[str] = []
        self.chat: dict = {}
        self.pages: dict[str, ctk.CTkFrame] = {}
        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        self.cur_image: dict | None = None
        self.preview_ref = None
        self.gallery_refs: list = []
        self.flash_job = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1) # This configures the main App window grid

        self._build_sidebar()
        self.main = ctk.CTkFrame(self, fg_color="transparent")
        self.main.grid(row=0, column=1, sticky="nsew")
        
        # FIX: Configure internal rows of the main container
        self.main.grid_rowconfigure(0, weight=1) # Content area expands
        self.main.grid_rowconfigure(1, weight=0) # Status bar fixed height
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
        chats = core.list_chats()
        if chats:
            self.load_chat(chats[0])
        else:
            self.new_chat()
        self.after(40, self._poll)

    # ==========================================
    # SMALL HELPERS
    # ==========================================

    @property
    def provider_id(self) -> str:
        label = self.provider_var.get()
        for pid, info in core.PROVIDERS.items():
            if info["label"] == label:
                return pid
        return "openai"

    def flash(self, text: str, color: str = GREEN) -> None:
        self.status.configure(text=text, text_color=color)
        if self.flash_job:
            self.after_cancel(self.flash_job)
        self.flash_job = self.after(3500, lambda: self.status.configure(text=""))

    def _persist(self) -> None:
        self.settings.update(
            provider=self.provider_id,
            model=self.model_var.get().strip(),
            persona=self.persona_var.get(),
            temperature=round(self.temp_var.get(), 2),
        )
        core.save_settings(self.settings)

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
        ).grid(row=5, column=0, padx=12, pady=(16, 8), sticky="ew")

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.refresh_chat_list())
        ctk.CTkEntry(
            side, placeholder_text="Search chats...", textvariable=self.search_var,
        ).grid(row=6, column=0, padx=12, pady=(0, 6), sticky="ew")

        ctk.CTkLabel(side, text="RECENT CHATS", text_color=GRAY,
                     font=ctk.CTkFont(size=11, weight="bold")
                     ).grid(row=7, column=0, padx=18, pady=(6, 0), sticky="w")

        self.chat_list = ctk.CTkScrollableFrame(side, fg_color="transparent")
        self.chat_list.grid(row=8, column=0, padx=4, pady=4, sticky="nsew")
        self.chat_list.grid_columnconfigure(0, weight=1)

    def show_page(self, name: str) -> None:
        self.pages[name].tkraise()
        for key, btn in self.nav_buttons.items():
            btn.configure(fg_color=("gray85", "gray22") if key == name else "transparent")
        if name == "gallery":
            self.refresh_gallery()
        elif name == "settings":
            self.refresh_stats()

    def refresh_chat_list(self) -> None:
        for child in self.chat_list.winfo_children():
            child.destroy()
        current = self.chat.get("id") if self.chat else None
        for chat in core.list_chats(self.search_var.get().strip())[:100]:
            active = chat["id"] == current
            row = ctk.CTkFrame(
                self.chat_list, corner_radius=8,
                fg_color=("gray85", "gray22") if active else "transparent",
            )
            row.grid(sticky="ew", padx=4, pady=1)
            row.grid_columnconfigure(0, weight=1)
            title = chat.get("title", "Chat")
            ctk.CTkButton(
                row, text=title[:24], anchor="w", height=30, fg_color="transparent",
                text_color=("gray10", "gray90"), hover_color=("gray78", "gray28"),
                command=lambda cid=chat["id"]: self.open_chat(cid),
            ).grid(row=0, column=0, sticky="ew")
            ctk.CTkButton(
                row, text="✎", width=26, height=26, fg_color="transparent",
                text_color=GRAY, hover_color=("gray78", "gray28"),
                command=lambda c=chat: self.rename_chat(c),
            ).grid(row=0, column=1, padx=(0, 2))
            ctk.CTkButton(
                row, text="✕", width=26, height=26, fg_color="transparent",
                text_color=GRAY, hover_color=RED,
                command=lambda c=chat: self.delete_chat(c),
            ).grid(row=0, column=2, padx=(0, 4))

    def open_chat(self, chat_id: str) -> None:
        if self.streaming:
            return self.flash("Wait for the reply to finish (or press Esc).", RED)
        chat = core.load_chat(chat_id)
        if chat:
            self.show_page("chat")
            self.load_chat(chat)

    def rename_chat(self, chat: dict) -> None:
        dialog = ctk.CTkInputDialog(text="New title:", title="Rename chat")
        title = (dialog.get_input() or "").strip()
        if title:
            chat["title"] = title[:80]
            core.save_chat(chat)
            if self.chat.get("id") == chat["id"]:
                self.chat["title"] = chat["title"]
            self.refresh_chat_list()

    def delete_chat(self, chat: dict) -> None:
        if self.streaming:
            return self.flash("Wait for the reply to finish.", RED)
        if not messagebox.askyesno("Delete chat", f"Delete '{chat.get('title', 'Chat')}'?"):
            return
        core.delete_chat(chat["id"])
        if self.chat.get("id") == chat["id"]:
            self.new_chat()
        self.refresh_chat_list()

    # ==========================================
    # CHAT PAGE
    # ==========================================

    def _build_chat_page(self) -> None:
        page = ctk.CTkFrame(self.main, fg_color="transparent")
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_rowconfigure(1, weight=1)
        page.grid_columnconfigure(0, weight=1)
        self.pages["chat"] = page

        bar = ctk.CTkFrame(page)
        bar.grid(row=0, column=0, padx=14, pady=(14, 6), sticky="ew")

        self.provider_var = ctk.StringVar(
            value=core.PROVIDERS[self.settings["provider"]]["label"])
        ctk.CTkOptionMenu(
            bar, variable=self.provider_var, width=130, fg_color=ACCENT,
            button_color=ACCENT_HOVER,
            values=[p["label"] for p in core.PROVIDERS.values()],
            command=self._on_provider,
        ).pack(side="left", padx=(10, 6), pady=10)

        self.model_var = ctk.StringVar(value=self.settings["model"])
        self.model_combo = ctk.CTkComboBox(
            bar, variable=self.model_var, width=250,
            values=core.PROVIDERS[self.settings["provider"]]["models"],
            command=lambda _v: self._persist(),
        )
        self.model_combo.pack(side="left", padx=6)

        self.persona_var = ctk.StringVar(value=self.settings["persona"])
        ctk.CTkOptionMenu(
            bar, variable=self.persona_var, width=130,
            values=list(core.PERSONAS), command=lambda _v: self._persist(),
        ).pack(side="left", padx=6)

        self.temp_var = ctk.DoubleVar(value=self.settings["temperature"])
        ctk.CTkLabel(bar, text="Creativity").pack(side="left", padx=(14, 4))
        ctk.CTkSlider(
            bar, from_=0, to=1.5, number_of_steps=15, width=110,
            variable=self.temp_var, command=self._on_temp,
        ).pack(side="left")
        self.temp_label = ctk.CTkLabel(bar, text=f"{self.temp_var.get():.1f}", width=30)
        self.temp_label.pack(side="left", padx=(4, 0))

        for text, cmd in (("Export", self.export_chat), ("Copy code", self.copy_code),
                          ("Clear", self.clear_chat)):
            ctk.CTkButton(
                bar, text=text, width=74, fg_color=("gray75", "gray28"),
                text_color=("gray10", "gray90"), hover_color=("gray65", "gray35"),
                command=cmd,
            ).pack(side="right", padx=(0, 8))

        self.box = ctk.CTkTextbox(page, wrap="word", font=(FONT, 14), corner_radius=12)
        self.box.grid(row=1, column=0, padx=14, pady=6, sticky="nsew")
        self.tb = self.box._textbox
        self._configure_tags()
        self.box.configure(state="disabled")

        quick = ctk.CTkFrame(page, fg_color="transparent")
        quick.grid(row=2, column=0, padx=14, sticky="ew")
        for text, template in QUICK_ACTIONS:
            ctk.CTkButton(
                quick, text=text, height=26, width=40, corner_radius=14,
                fg_color="transparent", border_width=1, border_color=GRAY,
                text_color=("gray20", "gray80"), hover_color=("gray80", "gray25"),
                command=lambda t=template: self._insert_template(t),
            ).pack(side="left", padx=(0, 6), pady=(2, 4))
        self.tok_label = ctk.CTkLabel(quick, text="", text_color=GRAY)
        self.tok_label.pack(side="right")

        bottom = ctk.CTkFrame(page, fg_color="transparent")
        bottom.grid(row=3, column=0, padx=14, pady=(0, 10), sticky="ew")
        bottom.grid_columnconfigure(0, weight=1)

        self.input = ctk.CTkTextbox(bottom, height=84, wrap="word", font=(FONT, 14),
                                    border_width=1, corner_radius=12)
        self.input.grid(row=0, column=0, sticky="ew")
        self.input._textbox.bind("<Return>", self._on_enter)

        buttons = ctk.CTkFrame(bottom, fg_color="transparent")
        buttons.grid(row=0, column=1, padx=(8, 0))
        self.send_btn = ctk.CTkButton(buttons, text="Send  ➤", width=104, fg_color=ACCENT,
                                      hover_color=ACCENT_HOVER, command=self.send)
        self.send_btn.grid(row=0, column=0, columnspan=2, pady=(0, 4))
        self.stop_btn = ctk.CTkButton(buttons, text="Stop", width=50, fg_color=RED,
                                      hover_color="#e04b4b", state="disabled",
                                      command=self.stop_stream)
        self.stop_btn.grid(row=1, column=0, padx=(0, 2))
        ctk.CTkButton(buttons, text="↻", width=24, fg_color=("gray75", "gray28"),
                      text_color=("gray10", "gray90"), hover_color=("gray65", "gray35"),
                      command=self.regenerate).grid(row=1, column=1)
        ctk.CTkButton(buttons, text="📎 File", width=104, height=24,
                      fg_color="transparent", border_width=1, border_color=GRAY,
                      text_color=("gray20", "gray80"), command=self.attach_file
                      ).grid(row=2, column=0, columnspan=2, pady=(4, 0))

    def _configure_tags(self) -> None:
        tb = self.tb
        tb.tag_configure("user_name", foreground="#9b87ff", font=(FONT, 12, "bold"), spacing1=14)
        tb.tag_configure("ai_name", foreground=GREEN, font=(FONT, 12, "bold"), spacing1=14)
        tb.tag_configure("h", font=(FONT, 16, "bold"), spacing1=8)
        tb.tag_configure("bold", font=(FONT, 14, "bold"))
        tb.tag_configure("icode", font=(MONO, 13), background="#2b3040", foreground="#e6edf3")
        tb.tag_configure("code", font=(MONO, 13), background="#1b1f2a", foreground="#e6edf3",
                         lmargin1=14, lmargin2=14, rmargin=14)
        tb.tag_configure("codelang", font=(MONO, 10), background="#1b1f2a",
                         foreground="#7d8590", lmargin1=14, spacing1=6)
        tb.tag_configure("error", foreground=RED)
        tb.tag_configure("hint", foreground="#8b93a7")

    def _ins(self, text: str, *tags: str) -> None:
        self.tb.insert("end", text, tags)

    def _on_provider(self, label: str) -> None:
        models = core.PROVIDERS[self.provider_id]["models"]
        self.model_combo.configure(values=models)
        self.model_var.set(models[0])
        self._persist()

    def _on_temp(self, value: float) -> None:
        self.temp_label.configure(text=f"{float(value):.1f}")

    def _on_enter(self, event):
        if event.state & 0x1:  # Shift+Enter inserts a newline
            return None
        self.send()
        return "break"

    def _insert_template(self, template: str) -> None:
        self.input.insert("1.0", template)
        self.input.focus_set()

    def _update_tokens(self) -> None:
        tokens = core.est_tokens(self.chat.get("messages", []))
        self.tok_label.configure(text=f"≈ {tokens:,} tokens in context")

    # ---------- rendering ----------

    def _render_rich(self, text: str) -> None:
        pos = 0
        for m in FENCE.finditer(text):
            self._render_text(text[pos:m.start()])
            self._ins(f" {m.group(1) or 'code'} \n", "codelang")
            self._ins(m.group(2).rstrip("\n") + "\n", "code")
            pos = m.end()
        self._render_text(text[pos:])
        self._ins("\n")

    def _render_text(self, text: str) -> None:
        text = text.strip("\n")
        if not text:
            return
        for line in text.split("\n"):
            head = re.match(r"^#{1,4}\s+(.*)", line)
            if head:
                self._ins(head.group(1) + "\n", "h")
                continue
            line = re.sub(r"^(\s*)[-*]\s+", r"\1• ", line)
            for part in INLINE.split(line):
                if len(part) > 4 and part.startswith("**") and part.endswith("**"):
                    self._ins(part[2:-2], "bold")
                elif len(part) > 2 and part.startswith("`") and part.endswith("`"):
                    self._ins(part[1:-1], "icode")
                else:
                    self._ins(part)
            self._ins("\n")

    def _render_message(self, role: str, content: str) -> None:
        if role == "user":
            self._ins("You\n", "user_name")
            self._ins(content + "\n")
        else:
            self._ins(f"{self.chat.get('model', 'Assistant')}\n", "ai_name")
            self._render_rich(content)

    def _welcome(self) -> None:
        self._ins("Welcome to Nebula AI Studio\n", "h")
        self._ins(
            "Pick a provider and model above, choose a persona, and start typing.\n"
            "Enter sends, Shift+Enter adds a new line, Esc stops a reply, Ctrl+N starts a new chat.\n"
            "Use the quick buttons below for common coding tasks, or attach a file with 📎.\n",
            "hint",
        )

    # ---------- chat lifecycle ----------

    def new_chat(self) -> None:
        if self.streaming:
            return self.flash("Wait for the reply to finish (or press Esc).", RED)
        self.chat = core.new_chat(self.provider_id, self.model_var.get().strip(),
                                  self.persona_var.get())
        self.show_page("chat")
        self.load_chat(self.chat)
        self.input.focus_set()

    def load_chat(self, chat: dict) -> None:
        self.chat = chat
        pid = chat.get("provider", self.settings["provider"])
        if pid in core.PROVIDERS:
            self.provider_var.set(core.PROVIDERS[pid]["label"])
            self.model_combo.configure(values=core.PROVIDERS[pid]["models"])
        self.model_var.set(chat.get("model", self.model_var.get()))
        if chat.get("persona") in core.PERSONAS:
            self.persona_var.set(chat["persona"])
        self.box.configure(state="normal")
        self.tb.delete("1.0", "end")
        if chat["messages"]:
            for m in chat["messages"]:
                self._render_message(m["role"], m["content"])
        else:
            self._welcome()
        self.box.configure(state="disabled")
        self.tb.see("end")
        self._update_tokens()
        self.refresh_chat_list()

    def clear_chat(self) -> None:
        if self.streaming or not self.chat.get("messages"):
            return
        if messagebox.askyesno("Clear", "Clear all messages in this chat?"):
            self.chat["messages"] = []
            core.save_chat(self.chat)
            self.load_chat(self.chat)

    def _system_prompt(self) -> str:
        persona = self.persona_var.get()
        if persona == "Custom":
            return self.settings.get("custom_prompt", "")
        return core.PERSONAS.get(persona, "")

    def send(self) -> None:
        if self.streaming:
            return
        text = self.input.get("1.0", "end").strip()
        if not text:
            return
        pid = self.provider_id
        if not core.get_key(pid):
            self.flash(f"No API key for {core.PROVIDERS[pid]['label']}. Open Settings.", RED)
            return
        self.input.delete("1.0", "end")
        self.chat["provider"] = pid
        self.chat["model"] = self.model_var.get().strip()
        self.chat["persona"] = self.persona_var.get()
        self.chat["messages"].append({"role": "user", "content": text})
        if len(self.chat["messages"]) == 1:
            self.chat["title"] = core.auto_title(text)
        self.box.configure(state="normal")
        if len(self.chat["messages"]) == 1:
            self.tb.delete("1.0", "end")
        self._render_message("user", text)
        self.box.configure(state="disabled")
        self._start_stream()

    def _start_stream(self) -> None:
        self.streaming = True
        self.stop_event.clear()
        self.buf = []
        self.send_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.box.configure(state="normal")
        self._ins(f"{self.chat['model']}\n", "ai_name")
        self.tb.mark_set("ast_start", "end-1c")
        self.tb.mark_gravity("ast_start", "left")
        self.box.configure(state="disabled")
        self.tb.see("end")

        args = (
            self.chat["provider"], self.chat["model"],
            core.trim_history(self.chat["messages"]), self._system_prompt(),
            float(self.temp_var.get()), int(self.settings["max_tokens"]),
        )
        threading.Thread(target=self._chat_worker, args=args, daemon=True).start()

    def _chat_worker(self, provider, model, messages, system, temperature, max_tokens) -> None:
        try:
            for piece in core.stream_chat(provider, model, messages, system,
                                          temperature, max_tokens, self.stop_event):
                self.events.put(("chunk", piece))
            self.events.put(("done", None))
        except Exception as exc:  # noqa: BLE001
            self.events.put(("error", core.friendly_error(exc)))

    def stop_stream(self) -> None:
        if self.streaming:
            self.stop_event.set()

    def regenerate(self) -> None:
        if self.streaming or not self.chat.get("messages"):
            return
        if self.chat["messages"][-1]["role"] == "assistant":
            self.chat["messages"].pop()
        if not self.chat["messages"]:
            return
        self.load_chat(self.chat)
        self._start_stream()

    def _finish_stream(self, error: str | None = None) -> None:
        full = "".join(self.buf)
        self.box.configure(state="normal")
        self.tb.delete("ast_start", "end-1c")
        if full.strip():
            self._render_rich(full)
            self.chat["messages"].append({"role": "assistant", "content": full})
        elif error:
            last = self.chat["messages"].pop() if self.chat["messages"] else None
            if last and last["role"] == "user":
                self.input.insert("1.0", last["content"])
        if error:
            self._ins(f"⚠ {error}\n", "error")
        elif not full.strip():
            self._ins("(no response)\n", "hint")
        self.box.configure(state="disabled")
        self.tb.see("end")
        self.streaming = False
        self.send_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        if self.chat["messages"]:
            core.save_chat(self.chat)
        self._update_tokens()
        self.refresh_chat_list()

    def attach_file(self) -> None:
        path = filedialog.askopenfilename(title="Attach a text or code file")
        if not path:
            return
        try:
            content = Path(path).read_text("utf-8", errors="replace")[:100_000]
        except OSError as exc:
            return self.flash(f"Could not read file: {exc}", RED)
        name = Path(path).name
        self.input.insert("end", f"\n\nFile: {name}\n```\n{content}\n```\n")
        self.flash(f"Attached {name}")

    def copy_code(self) -> None:
        code = core.last_code_block(self.chat.get("messages", []))
        if not code:
            return self.flash("No code block in the last replies.", RED)
        self.clipboard_clear()
        self.clipboard_append(code)
        self.flash("Code copied to clipboard")

    def export_chat(self) -> None:
        if not self.chat.get("messages"):
            return self.flash("Nothing to export yet.", RED)
        path = filedialog.asksaveasfilename(
            defaultextension=".md", initialfile=f"{self.chat['title'][:30]}.md",
            filetypes=[("Markdown", "*.md")])
        if path:
            Path(path).write_text(core.chat_to_markdown(self.chat), "utf-8")
            self.flash("Chat exported")

    # ==========================================
    # IMAGE STUDIO
    # ==========================================

    def _build_image_page(self) -> None:
        page = ctk.CTkFrame(self.main, fg_color="transparent")
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_columnconfigure(1, weight=1)
        page.grid_rowconfigure(0, weight=1)
        self.pages["image"] = page

        left = ctk.CTkFrame(page, width=360)
        left.grid(row=0, column=0, padx=(14, 7), pady=14, sticky="ns")
        left.grid_propagate(False)
        left.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(left, text="Image Studio", font=ctk.CTkFont(size=18, weight="bold")
                     ).grid(row=0, column=0, padx=16, pady=(16, 4), sticky="w")
        ctk.CTkLabel(left, text="Describe what you want to see", text_color=GRAY
                     ).grid(row=1, column=0, padx=16, sticky="w")

        self.img_prompt = ctk.CTkTextbox(left, height=130, wrap="word", border_width=1)
        self.img_prompt.grid(row=2, column=0, padx=16, pady=8, sticky="ew")

        tools = ctk.CTkFrame(left, fg_color="transparent")
        tools.grid(row=3, column=0, padx=16, sticky="ew")
        ctk.CTkButton(tools, text="✨ Enhance", width=110, command=self.enhance,
                      fg_color=("gray75", "gray28"), text_color=("gray10", "gray90")
                      ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(tools, text="🎲 Surprise me", width=110, command=self.surprise,
                      fg_color=("gray75", "gray28"), text_color=("gray10", "gray90")
                      ).pack(side="left")

        self.style_var = ctk.StringVar(value=self.settings["image_style"])
        self.size_var = ctk.StringVar(value=self.settings["image_size"])
        self.quality_var = ctk.StringVar(value=self.settings["image_quality"])
        row = 4
        for label, var, values in (("Style", self.style_var, list(core.IMAGE_STYLES)),
                                   ("Size", self.size_var, core.IMAGE_SIZES),
                                   ("Quality", self.quality_var, core.IMAGE_QUALITIES)):
            ctk.CTkLabel(left, text=label, text_color=GRAY
                         ).grid(row=row, column=0, padx=16, pady=(10, 0), sticky="w")
            ctk.CTkOptionMenu(left, variable=var, values=values
                              ).grid(row=row + 1, column=0, padx=16, sticky="ew")
            row += 2

        self.gen_btn = ctk.CTkButton(left, text="Generate image", height=42, fg_color=ACCENT,
                                     hover_color=ACCENT_HOVER, font=ctk.CTkFont(weight="bold"),
                                     command=self.generate)
        self.gen_btn.grid(row=row, column=0, padx=16, pady=(18, 6), sticky="ew")
        self.progress = ctk.CTkProgressBar(left, mode="indeterminate", progress_color=ACCENT)
        self.progress.grid(row=row + 1, column=0, padx=16, sticky="ew")
        self.progress.set(0)
        self.img_status = ctk.CTkLabel(left, text="", text_color=GRAY, wraplength=320,
                                       justify="left")
        self.img_status.grid(row=row + 2, column=0, padx=16, pady=6, sticky="w")

        right = ctk.CTkFrame(page)
        right.grid(row=0, column=1, padx=(7, 14), pady=14, sticky="nsew")
        right.grid_rowconfigure(0, weight=1)
        right.grid_columnconfigure(0, weight=1)

        self.preview = ctk.CTkLabel(right, text="Your image appears here", text_color=GRAY)
        self.preview.grid(row=0, column=0, padx=16, pady=16, sticky="nsew")
        self.caption = ctk.CTkLabel(right, text="", wraplength=560, text_color=GRAY)
        self.caption.grid(row=1, column=0, padx=16, sticky="ew")

        actions = ctk.CTkFrame(right, fg_color="transparent")
        actions.grid(row=2, column=0, pady=12)
        for text, cmd in (("💾 Save as", self.save_image_as), ("📂 Open folder", self.open_images),
                          ("↺ Reuse prompt", self.reuse_prompt), ("🗑 Delete", self.delete_current)):
            ctk.CTkButton(actions, text=text, width=118, command=cmd,
                          fg_color=("gray75", "gray28"), text_color=("gray10", "gray90"),
                          hover_color=("gray65", "gray35")).pack(side="left", padx=4)

    def surprise(self) -> None:
        self.img_prompt.delete("1.0", "end")
        self.img_prompt.insert("1.0", random.choice(core.SURPRISE_PROMPTS))

    def enhance(self) -> None:
        idea = self.img_prompt.get("1.0", "end").strip()
        if not idea:
            return self.flash("Type a short idea first.", RED)
        pid = self.provider_id
        if not core.get_key(pid):
            return self.flash(f"No API key for {core.PROVIDERS[pid]['label']}.", RED)
        self._img_busy(True, "Enhancing prompt...")
        model = self.model_var.get().strip()

        def work() -> None:
            try:
                self.events.put(("enh_done", core.enhance_prompt(pid, model, idea)))
            except Exception as exc:  # noqa: BLE001
                self.events.put(("img_error", core.friendly_error(exc)))

        threading.Thread(target=work, daemon=True).start()

    def generate(self) -> None:
        prompt = self.img_prompt.get("1.0", "end").strip()
        if not prompt:
            return self.flash("Describe your image first.", RED)
        if not core.get_key("openai"):
            return self.flash("Image generation needs an OpenAI key (Settings).", RED)
        self._img_busy(True, "Generating... this can take up to a minute.")
        args = (prompt, self.style_var.get(), self.size_var.get(), self.quality_var.get(),
                self.settings["image_model"])
        self.settings.update(image_style=args[1], image_size=args[2], image_quality=args[3])

        def work() -> None:
            try:
                self.events.put(("img_done", core.generate_image(*args)))
            except Exception as exc:  # noqa: BLE001
                self.events.put(("img_error", core.friendly_error(exc)))

        threading.Thread(target=work, daemon=True).start()

    def _img_busy(self, busy: bool, text: str = "") -> None:
        self.gen_btn.configure(state="disabled" if busy else "normal")
        self.img_status.configure(text=text, text_color=GRAY)
        if busy:
            self.progress.start()
        else:
            self.progress.stop()
            self.progress.set(0)

    def show_image(self, meta: dict) -> None:
        self.cur_image = meta
        img = Image.open(meta["path"])
        img.thumbnail((620, 620))
        self.preview_ref = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
        self.preview.configure(image=self.preview_ref, text="")
        info = f"{meta.get('style', '')} • {meta.get('size', '')} • {meta.get('quality', '')}"
        self.caption.configure(text=f"{meta.get('prompt', '')}\n{info}")

    def save_image_as(self) -> None:
        if not self.cur_image:
            return self.flash("No image selected.", RED)
        src = Path(self.cur_image["path"])
        dest = filedialog.asksaveasfilename(defaultextension=".png", initialfile=src.name,
                                            filetypes=[("PNG image", "*.png")])
        if dest:
            shutil.copy(src, dest)
            self.flash("Image saved")

    def open_images(self) -> None:
        core.open_path(core.IMAGES_DIR)

    def reuse_prompt(self) -> None:
        if self.cur_image:
            self.img_prompt.delete("1.0", "end")
            self.img_prompt.insert("1.0", self.cur_image.get("prompt", ""))
            self.style_var.set(self.cur_image.get("style", "None"))

    def delete_current(self) -> None:
        if not self.cur_image:
            return
        if messagebox.askyesno("Delete image", "Delete this image permanently?"):
            core.delete_image(self.cur_image["path"])
            self.cur_image = None
            self.preview.configure(image=None, text="Your image appears here")
            self.caption.configure(text="")
            self.flash("Image deleted")

    # ==========================================
    # GALLERY
    # ==========================================

    def _build_gallery_page(self) -> None:
        page = ctk.CTkFrame(self.main, fg_color="transparent")
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_rowconfigure(1, weight=1)
        page.grid_columnconfigure(0, weight=1)
        self.pages["gallery"] = page

        ctk.CTkLabel(page, text="Gallery", font=ctk.CTkFont(size=20, weight="bold")
                     ).grid(row=0, column=0, padx=20, pady=(18, 4), sticky="w")
        self.gallery = ctk.CTkScrollableFrame(page, fg_color="transparent")
        self.gallery.grid(row=1, column=0, padx=14, pady=8, sticky="nsew")
        for col in range(4):
            self.gallery.grid_columnconfigure(col, weight=1)

    def refresh_gallery(self) -> None:
        for child in self.gallery.winfo_children():
            child.destroy()
        self.gallery_refs = []
        items = core.list_images()[:80]
        if not items:
            ctk.CTkLabel(self.gallery, text="No images yet. Create one in Image Studio.",
                         text_color=GRAY).grid(row=0, column=0, columnspan=4, pady=40)
            return
        for i, meta in enumerate(items):
            try:
                img = Image.open(meta["path"])
                img.thumbnail((190, 190))
            except OSError:
                continue
            ref = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
            self.gallery_refs.append(ref)
            ctk.CTkButton(
                self.gallery, text="", image=ref, width=200, height=200,
                fg_color="transparent", hover_color=("gray80", "gray25"),
                command=lambda m=meta: self._open_from_gallery(m),
            ).grid(row=i // 4, column=i % 4, padx=6, pady=6)

    def _open_from_gallery(self, meta: dict) -> None:
        self.show_page("image")
        self.show_image(meta)

    # ==========================================
    # SETTINGS
    # ==========================================

    def _build_settings_page(self) -> None:
        page = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        page.grid(row=0, column=0, sticky="nsew")
        page.grid_columnconfigure(0, weight=1)
        self.pages["settings"] = page

        ctk.CTkLabel(page, text="Settings", font=ctk.CTkFont(size=20, weight="bold")
                     ).grid(row=0, column=0, padx=20, pady=(18, 8), sticky="w")

        keys = ctk.CTkFrame(page)
        keys.grid(row=1, column=0, padx=20, pady=8, sticky="ew")
        keys.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(keys, text="API keys (stored locally in .env)",
                     font=ctk.CTkFont(weight="bold")
                     ).grid(row=0, column=0, columnspan=3, padx=14, pady=(12, 6), sticky="w")
        self.key_entries: dict[str, ctk.CTkEntry] = {}
        for i, (pid, info) in enumerate(core.PROVIDERS.items(), start=1):
            ctk.CTkLabel(keys, text=info["label"]).grid(row=i, column=0, padx=14, pady=5, sticky="w")
            entry = ctk.CTkEntry(keys, show="•", placeholder_text=info["env"])
            entry.grid(row=i, column=1, padx=6, pady=5, sticky="ew")
            if core.get_key(pid):
                entry.insert(0, core.get_key(pid))
            self.key_entries[pid] = entry
        self.show_keys = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(keys, text="Show keys", variable=self.show_keys,
                        command=self._toggle_keys
                        ).grid(row=4, column=1, padx=6, pady=(4, 12), sticky="w")

        prefs = ctk.CTkFrame(page)
        prefs.grid(row=2, column=0, padx=20, pady=8, sticky="ew")
        prefs.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(prefs, text="Preferences", font=ctk.CTkFont(weight="bold")
                     ).grid(row=0, column=0, columnspan=2, padx=14, pady=(12, 6), sticky="w")

        ctk.CTkLabel(prefs, text="Max reply tokens").grid(row=1, column=0, padx=14, pady=5, sticky="w")
        self.max_tokens_entry = ctk.CTkEntry(prefs, width=120)
        self.max_tokens_entry.insert(0, str(self.settings["max_tokens"]))
        self.max_tokens_entry.grid(row=1, column=1, padx=6, sticky="w")

        ctk.CTkLabel(prefs, text="Image model").grid(row=2, column=0, padx=14, pady=5, sticky="w")
        self.image_model_entry = ctk.CTkEntry(prefs, width=220)
        self.image_model_entry.insert(0, self.settings["image_model"])
        self.image_model_entry.grid(row=2, column=1, padx=6, sticky="w")

        ctk.CTkLabel(prefs, text="Appearance").grid(row=3, column=0, padx=14, pady=5, sticky="w")
        self.appearance_var = ctk.StringVar(value=self.settings["appearance"])
        ctk.CTkOptionMenu(prefs, variable=self.appearance_var, values=["dark", "light", "system"],
                          command=ctk.set_appearance_mode, width=140
                          ).grid(row=3, column=1, padx=6, sticky="w")

        ctk.CTkLabel(prefs, text="Custom persona prompt").grid(
            row=4, column=0, padx=14, pady=5, sticky="nw")
        self.custom_prompt = ctk.CTkTextbox(prefs, height=100, border_width=1)
        self.custom_prompt.insert("1.0", self.settings.get("custom_prompt", ""))
        self.custom_prompt.grid(row=4, column=1, padx=6, pady=(5, 12), sticky="ew")

        ctk.CTkButton(page, text="Save settings", fg_color=ACCENT, hover_color=ACCENT_HOVER,
                      command=self.save_settings).grid(row=3, column=0, padx=20, pady=8, sticky="w")

        stats = ctk.CTkFrame(page)
        stats.grid(row=4, column=0, padx=20, pady=8, sticky="ew")
        self.stats_label = ctk.CTkLabel(stats, text="", justify="left")
        self.stats_label.pack(padx=14, pady=12, anchor="w")
        ctk.CTkButton(stats, text="Open data folder", width=140,
                      command=lambda: core.open_path(core.DATA_DIR)).pack(padx=14, pady=(0, 12), anchor="w")

    def _toggle_keys(self) -> None:
        for entry in self.key_entries.values():
            entry.configure(show="" if self.show_keys.get() else "•")

    def save_settings(self) -> None:
        core.save_keys({pid: e.get() for pid, e in self.key_entries.items()})
        core.load_env()
        try:
            self.settings["max_tokens"] = max(64, int(self.max_tokens_entry.get()))
        except ValueError:
            self.max_tokens_entry.delete(0, "end")
            self.max_tokens_entry.insert(0, str(self.settings["max_tokens"]))
        self.settings["image_model"] = self.image_model_entry.get().strip() or "gpt-image-2"
        self.settings["appearance"] = self.appearance_var.get()
        self.settings["custom_prompt"] = self.custom_prompt.get("1.0", "end").strip()
        core.save_settings(self.settings)
        self._update_status_dots()
        self.flash("Settings saved")

    def refresh_stats(self) -> None:
        s = core.usage_stats()
        self.stats_label.configure(
            text=f"Chats: {s['chats']}    Messages: {s['messages']}    Images: {s['images']}")

    # ==========================================
    # STATUS BAR AND EVENT LOOP
    # ==========================================

    def _build_status_bar(self) -> None:
        bar = ctk.CTkFrame(self.main, height=28, corner_radius=0)
        bar.grid(row=1, column=0, sticky="ew")
        self.dots: dict[str, ctk.CTkLabel] = {}
        for pid, info in core.PROVIDERS.items():
            label = ctk.CTkLabel(bar, text=f"● {info['label']}", font=ctk.CTkFont(size=11))
            label.pack(side="left", padx=10)
            self.dots[pid] = label
        self.status = ctk.CTkLabel(bar, text="", font=ctk.CTkFont(size=11))
        self.status.pack(side="right", padx=12)
        self._update_status_dots()

    def _update_status_dots(self) -> None:
        for pid, label in self.dots.items():
            label.configure(text_color=GREEN if core.get_key(pid) else GRAY)

    def _poll(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                try:
                    self._handle(kind, payload)
                except Exception:  # noqa: BLE001
                    traceback.print_exc()
        except queue.Empty:
            pass
        self.after(40, self._poll)

    def _handle(self, kind: str, payload) -> None:
        if kind == "chunk":
            self.buf.append(payload)
            self.box.configure(state="normal")
            self._ins(payload)
            self.box.configure(state="disabled")
            self.tb.see("end")
        elif kind == "done":
            self._finish_stream()
        elif kind == "error":
            self._finish_stream(error=payload)
        elif kind == "img_done":
            self._img_busy(False, "Done!")
            self.show_image(payload)
        elif kind == "enh_done":
            self._img_busy(False, "Prompt enhanced.")
            self.img_prompt.delete("1.0", "end")
            self.img_prompt.insert("1.0", payload)
        elif kind == "img_error":
            self._img_busy(False)
            self.img_status.configure(text=f"⚠ {payload}", text_color=RED)


def main() -> None:
    App().mainloop()


if __name__ == "__main__":
    main()
