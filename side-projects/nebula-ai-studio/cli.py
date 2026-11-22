"""Nebula AI Studio - terminal version.

Shares chats, settings, keys and images with the GUI (app.py).

  python cli.py                     interactive chat
  python cli.py -c                  continue the latest chat
  python cli.py "your question"     one-shot answer, then exit
  cat main.py | python cli.py "review this code"
"""
from __future__ import annotations

import argparse
import getpass
import os
import re
import sys
import threading
import time
from pathlib import Path

import core

try:  # arrow keys and history in the prompt
    import readline  # noqa: F401
    HAS_READLINE = True
except ImportError:
    HAS_READLINE = False

USE_COLOR = sys.stdout.isatty() and os.getenv("NO_COLOR") is None
if USE_COLOR and os.name == "nt":
    os.system("")  # enables ANSI colors on Windows 10+

PURPLE, GREEN, RED, GRAY, CYAN, BOLD = "38;5;99", "38;5;79", "38;5;203", "38;5;244", "38;5;116", "1"


def c(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m" if USE_COLOR else text


def info(text: str) -> None:
    print(c(text, GRAY))


def warn(text: str) -> None:
    print(c(f"! {text}", RED))


# ==========================================
# FORMATTING
# ==========================================

INLINE_BOLD = re.compile(r"\*\*([^*]+)\*\*")
INLINE_CODE = re.compile(r"`([^`\n]+)`")


def fmt_inline(text: str) -> str:
    text = INLINE_CODE.sub(lambda m: c(m.group(1), CYAN), text)
    return INLINE_BOLD.sub(lambda m: c(m.group(1), BOLD), text)


def print_line(line: str, in_code: bool) -> bool:
    """Print one line of a reply with light Markdown styling. Returns new in_code state."""
    if line.strip().startswith("```"):
        if not in_code:
            lang = line.strip()[3:].strip() or "code"
            print(c(f"  ┌─ {lang}", GRAY))
            return True
        print(c("  └─", GRAY))
        return False
    if in_code:
        print(c("  │ ", GRAY) + c(line, CYAN))
        return True
    head = re.match(r"^#{1,4}\s+(.*)", line)
    if head:
        print(c(head.group(1), PURPLE + ";1"))
        return False
    line = re.sub(r"^(\s*)[-*]\s+", r"\1• ", line)
    print(fmt_inline(line))
    return False


class Spinner:
    FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

    def __init__(self, text: str) -> None:
        self.text = text
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        i = 0
        while not self.stop.is_set():
            sys.stdout.write(f"\r{c(self.FRAMES[i % 10], PURPLE)} {self.text}")
            sys.stdout.flush()
            i += 1
            time.sleep(0.1)

    def __enter__(self) -> "Spinner":
        if USE_COLOR:
            self.thread.start()
        else:
            print(self.text)
        return self

    def __exit__(self, *_exc) -> None:
        self.stop.set()
        if USE_COLOR:
            self.thread.join()
            sys.stdout.write("\r" + " " * (len(self.text) + 4) + "\r")
            sys.stdout.flush()


# ==========================================
# SESSION
# ==========================================

class Session:
    def __init__(self, args: argparse.Namespace) -> None:
        self.settings = core.load_settings()
        self.provider = args.provider or self.settings["provider"]
        if args.model:
            self.model = args.model
        elif args.provider and args.provider != self.settings["provider"]:
            self.model = core.PROVIDERS[self.provider]["models"][0]
        else:
            self.model = self.settings["model"]
        self.persona = args.persona or self.settings["persona"]
        self.temp = float(self.settings["temperature"])
        self.chat: dict = {}
        self.listing: list[dict] = []
        self.gallery: list[dict] = []
        self.autoopen = True
        self.new()

    def new(self) -> None:
        self.chat = core.new_chat(self.provider, self.model, self.persona)

    def system_prompt(self) -> str:
        if self.persona == "Custom":
            return self.settings.get("custom_prompt", "")
        return core.PERSONAS.get(self.persona, "")

    def save(self) -> None:
        self.settings.update(provider=self.provider, model=self.model,
                             persona=self.persona, temperature=self.temp)
        core.save_settings(self.settings)


# ==========================================
# CHAT
# ==========================================

def stream_reply(s: Session) -> None:
    pid = s.provider
    s.chat.update(provider=pid, model=s.model, persona=s.persona)
    stop = threading.Event()
    buf: list[str] = []
    pending, in_code = "", False
    print(c(f"\n{s.model}", GREEN + ";1"))
    try:
        for piece in core.stream_chat(
            pid, s.model, core.trim_history(s.chat["messages"]), s.system_prompt(),
            s.temp, int(s.settings["max_tokens"]), stop,
        ):
            buf.append(piece)
            pending += piece
            while "\n" in pending:
                line, pending = pending.split("\n", 1)
                in_code = print_line(line, in_code)
    except KeyboardInterrupt:
        stop.set()
        info("\n[stopped]")
    except Exception as exc:  # noqa: BLE001
        warn(core.friendly_error(exc))
        if not buf and s.chat["messages"] and s.chat["messages"][-1]["role"] == "user":
            s.chat["messages"].pop()  # let the user retry cleanly
            return
    if pending:
        print_line(pending, in_code)
    full = "".join(buf)
    if full.strip():
        s.chat["messages"].append({"role": "assistant", "content": full})
        core.save_chat(s.chat)
        info(f"\n≈ {core.est_tokens(s.chat['messages']):,} tokens in context")


def ask(s: Session, text: str) -> None:
    if not core.get_key(s.provider):
        warn(f"No API key for {core.PROVIDERS[s.provider]['label']}. Use /setkey {s.provider}")
        return
    s.chat["messages"].append({"role": "user", "content": text})
    if len(s.chat["messages"]) == 1:
        s.chat["title"] = core.auto_title(text)
    stream_reply(s)


# ==========================================
# COMMANDS
# ==========================================

def pick(arg: str, options: list[str], what: str) -> str | None:
    """Resolve a number or a (partial) name from a list of options."""
    arg = arg.strip()
    if arg.isdigit() and 1 <= int(arg) <= len(options):
        return options[int(arg) - 1]
    matches = [o for o in options if o.lower() == arg.lower()] or \
              [o for o in options if o.lower().startswith(arg.lower())]
    if arg and len(matches) == 1:
        return matches[0]
    warn(f"Unknown {what}: '{arg}'")
    return None


def show_options(options: list[str], current: str) -> None:
    for i, opt in enumerate(options, 1):
        mark = c("●", GREEN) if opt == current else " "
        print(f" {mark} {i}. {opt}")


def cmd_help(s: Session, arg: str) -> None:
    print(c("Commands", PURPLE + ";1"))
    for name, (_fn, desc) in COMMANDS.items():
        print(f"  {c('/' + name, CYAN):<22} {desc}")
    info("\nEnd a line with \\ for multi-line input, or wrap text in \"\"\" lines. Ctrl+C stops a reply.")


def cmd_new(s: Session, arg: str) -> None:
    s.new()
    info("Started a new chat.")


def cmd_chats(s: Session, arg: str) -> None:
    s.listing = core.list_chats(arg.strip())[:20]
    if not s.listing:
        return info("No chats found.")
    for i, ch in enumerate(s.listing, 1):
        mark = "*" if ch["id"] == s.chat.get("id") else " "
        when = ch.get("updated", "")[:16].replace("T", " ")
        print(f" {mark}{i:>2}. {ch.get('title', '')[:48]:<48} {c(when, GRAY)}")
    info("Use /load <number> to open one.")


def cmd_load(s: Session, arg: str) -> None:
    arg = arg.strip()
    chat = None
    if arg.isdigit() and 1 <= int(arg) <= len(s.listing):
        chat = core.load_chat(s.listing[int(arg) - 1]["id"])
    elif arg:
        found = [x for x in core.list_chats() if x["id"].startswith(arg)]
        chat = found[0] if found else None
    if not chat:
        return warn("Chat not found. Run /chats first, then /load <number>.")
    s.chat = chat
    if chat.get("provider") in core.PROVIDERS:
        s.provider, s.model = chat["provider"], chat.get("model", s.model)
    s.persona = chat.get("persona", s.persona)
    print(c(f"Loaded: {chat['title']} ({len(chat['messages'])} messages)", GREEN))
    for m in chat["messages"][-2:]:
        who = "You" if m["role"] == "user" else s.model
        print(c(f"{who}: ", PURPLE if m["role"] == "user" else GREEN) + m["content"][:300].replace("\n", " "))


def cmd_rename(s: Session, arg: str) -> None:
    if not arg.strip():
        return warn("Usage: /rename <new title>")
    s.chat["title"] = arg.strip()[:80]
    if s.chat["messages"]:
        core.save_chat(s.chat)
    info("Renamed.")


def cmd_delete(s: Session, arg: str) -> None:
    arg = arg.strip()
    target = s.listing[int(arg) - 1] if arg.isdigit() and 1 <= int(arg) <= len(s.listing) else s.chat
    if input(f"Delete '{target.get('title', 'chat')}'? [y/N] ").strip().lower() != "y":
        return
    core.delete_chat(target["id"])
    if target["id"] == s.chat.get("id"):
        s.new()
    info("Deleted.")


def cmd_export(s: Session, arg: str) -> None:
    if not s.chat["messages"]:
        return warn("Nothing to export yet.")
    safe = re.sub(r"[^\w\- ]+", "", s.chat["title"]).strip() or "chat"
    path = Path(arg.strip() or f"{safe[:30]}.md")
    path.write_text(core.chat_to_markdown(s.chat), "utf-8")
    info(f"Exported to {path.resolve()}")


def cmd_clear(s: Session, arg: str) -> None:
    s.chat["messages"] = []
    info("Messages cleared.")
    if USE_COLOR:
        sys.stdout.write("\033[2J\033[H")


def cmd_retry(s: Session, arg: str) -> None:
    msgs = s.chat["messages"]
    if msgs and msgs[-1]["role"] == "assistant":
        msgs.pop()
    if not msgs:
        return warn("Nothing to retry.")
    stream_reply(s)


def cmd_file(s: Session, arg: str) -> None:
    parts = arg.strip().split(None, 1)
    if not parts:
        return warn("Usage: /file <path> [question]")
    path = Path(parts[0]).expanduser()
    try:
        content = path.read_text("utf-8", errors="replace")[:100_000]
    except OSError as exc:
        return warn(f"Could not read file: {exc}")
    question = parts[1] if len(parts) > 1 else "Explain this file:"
    ask(s, f"{question}\n\nFile: {path.name}\n```\n{content}\n```")


def cmd_code(s: Session, arg: str) -> None:
    code = core.last_code_block(s.chat["messages"])
    print(code if code else c("No code block in the last replies.", GRAY))


def cmd_savecode(s: Session, arg: str) -> None:
    code = core.last_code_block(s.chat["messages"])
    if not code or not arg.strip():
        return warn("Usage: /savecode <path> (needs a code block in a recent reply)")
    Path(arg.strip()).expanduser().write_text(code + "\n", "utf-8")
    info(f"Saved to {arg.strip()}")


def cmd_provider(s: Session, arg: str) -> None:
    ids = list(core.PROVIDERS)
    if not arg.strip():
        for i, pid in enumerate(ids, 1):
            dot = c("●", GREEN if core.get_key(pid) else GRAY)
            mark = "<" if pid == s.provider else ""
            print(f" {dot} {i}. {pid:<8} {core.PROVIDERS[pid]['label']} {c(mark, GREEN)}")
        return
    chosen = pick(arg, ids, "provider")
    if chosen:
        s.provider, s.model = chosen, core.PROVIDERS[chosen]["models"][0]
        info(f"Provider: {chosen}, model: {s.model}")


def cmd_model(s: Session, arg: str) -> None:
    models = core.PROVIDERS[s.provider]["models"]
    if not arg.strip():
        show_options(models, s.model)
        return info("Use /model <number> or /model <any model id>.")
    arg = arg.strip()
    s.model = models[int(arg) - 1] if arg.isdigit() and 1 <= int(arg) <= len(models) else arg
    info(f"Model: {s.model}")


def cmd_persona(s: Session, arg: str) -> None:
    names = list(core.PERSONAS)
    if not arg.strip():
        return show_options(names, s.persona)
    chosen = pick(arg, names, "persona")
    if chosen:
        s.persona = chosen
        info(f"Persona: {chosen}")


def cmd_temp(s: Session, arg: str) -> None:
    try:
        s.temp = min(1.5, max(0.0, float(arg)))
    except ValueError:
        return info(f"Creativity is {s.temp:.1f}. Use /temp 0 to 1.5")
    info(f"Creativity: {s.temp:.1f}")


def _image_setting(key: str, options: list[str], label: str):
    def run(s: Session, arg: str) -> None:
        if not arg.strip():
            return show_options(options, s.settings[key])
        chosen = pick(arg, options, label)
        if chosen:
            s.settings[key] = chosen
            info(f"Image {label}: {chosen}")
    return run


def _generate(s: Session, prompt: str) -> None:
    if not core.get_key("openai"):
        return warn("Image generation needs an OpenAI key. Use /setkey openai")
    try:
        with Spinner("Generating image..."):
            meta = core.generate_image(
                prompt, s.settings["image_style"], s.settings["image_size"],
                s.settings["image_quality"], s.settings["image_model"])
    except KeyboardInterrupt:
        return info("Cancelled.")
    except Exception as exc:  # noqa: BLE001
        return warn(core.friendly_error(exc))
    print(c("Image saved: ", GREEN) + meta["path"])
    if s.autoopen:
        core.open_path(meta["path"])


def cmd_image(s: Session, arg: str) -> None:
    if not arg.strip():
        return warn("Usage: /image <description>")
    _generate(s, arg.strip())


def cmd_enhance(s: Session, arg: str) -> None:
    if not arg.strip():
        return warn("Usage: /enhance <short idea>")
    if not core.get_key(s.provider):
        return warn(f"No API key for {s.provider}.")
    try:
        with Spinner("Enhancing prompt..."):
            better = core.enhance_prompt(s.provider, s.model, arg.strip())
    except Exception as exc:  # noqa: BLE001
        return warn(core.friendly_error(exc))
    print(c("\n" + better + "\n", CYAN))
    if input("Generate this image now? [y/N] ").strip().lower() == "y":
        _generate(s, better)


def cmd_gallery(s: Session, arg: str) -> None:
    s.gallery = core.list_images()[:15]
    if not s.gallery:
        return info("No images yet. Try /image <description>")
    for i, meta in enumerate(s.gallery, 1):
        print(f" {i:>2}. {meta.get('prompt', '')[:60]:<60} {c(meta.get('style', ''), GRAY)}")
    info("Use /view <number> to open one, /folder to open the folder.")


def cmd_view(s: Session, arg: str) -> None:
    if not s.gallery:
        cmd_gallery(s, "")
    if arg.strip().isdigit() and 1 <= int(arg) <= len(s.gallery):
        core.open_path(s.gallery[int(arg) - 1]["path"])
    else:
        warn("Usage: /view <number> (see /gallery)")


def cmd_folder(s: Session, arg: str) -> None:
    core.open_path(core.IMAGES_DIR)


def cmd_autoopen(s: Session, arg: str) -> None:
    s.autoopen = not s.autoopen
    info(f"Auto-open generated images: {'on' if s.autoopen else 'off'}")


def cmd_keys(s: Session, arg: str) -> None:
    for pid, info_ in core.PROVIDERS.items():
        state = c("set", GREEN) if core.get_key(pid) else c("missing", RED)
        print(f"  {info_['label']:<14} {state}")


def cmd_setkey(s: Session, arg: str) -> None:
    chosen = pick(arg or "", list(core.PROVIDERS), "provider")
    if not chosen:
        return info("Usage: /setkey openai|nvidia|gemini")
    key = getpass.getpass(f"{core.PROVIDERS[chosen]['label']} API key (hidden): ").strip()
    if key:
        core.save_keys({chosen: key})
        core.load_env()
        info("Key saved to .env")


def cmd_stats(s: Session, arg: str) -> None:
    st = core.usage_stats()
    print(f"Chats: {st['chats']}   Messages: {st['messages']}   Images: {st['images']}")
    print(f"Now: {s.provider} / {s.model} / {s.persona} / creativity {s.temp:.1f}")


COMMANDS = {
    "help": (cmd_help, "show this help"),
    "new": (cmd_new, "start a new chat"),
    "chats": (cmd_chats, "list saved chats (optional search text)"),
    "load": (cmd_load, "open a chat: /load <number>"),
    "rename": (cmd_rename, "rename the current chat"),
    "delete": (cmd_delete, "delete current chat or /delete <number>"),
    "export": (cmd_export, "export the chat to Markdown"),
    "clear": (cmd_clear, "clear messages of this chat"),
    "retry": (cmd_retry, "regenerate the last reply"),
    "file": (cmd_file, "send a file: /file <path> [question]"),
    "code": (cmd_code, "show the last code block"),
    "savecode": (cmd_savecode, "save the last code block to a file"),
    "provider": (cmd_provider, "list or switch provider"),
    "model": (cmd_model, "list or switch model (any model id works)"),
    "persona": (cmd_persona, "list or switch persona"),
    "temp": (cmd_temp, "set creativity 0 - 1.5"),
    "image": (cmd_image, "generate an image: /image <description>"),
    "enhance": (cmd_enhance, "let the AI improve an image prompt"),
    "style": (_image_setting("image_style", list(core.IMAGE_STYLES), "style"), "list or set image style"),
    "size": (_image_setting("image_size", core.IMAGE_SIZES, "size"), "list or set image size"),
    "quality": (_image_setting("image_quality", core.IMAGE_QUALITIES, "quality"), "list or set image quality"),
    "gallery": (cmd_gallery, "list generated images"),
    "view": (cmd_view, "open an image from /gallery"),
    "folder": (cmd_folder, "open the images folder"),
    "autoopen": (cmd_autoopen, "toggle opening new images automatically"),
    "keys": (cmd_keys, "show which API keys are set"),
    "setkey": (cmd_setkey, "save an API key: /setkey openai"),
    "stats": (cmd_stats, "usage statistics"),
    "exit": (None, "quit (also /quit or Ctrl+D)"),
}


def handle_command(s: Session, line: str) -> bool:
    name, _, arg = line[1:].partition(" ")
    name = name.lower()
    if name in ("exit", "quit", "q"):
        return False
    entry = COMMANDS.get(name)
    if not entry:
        warn(f"Unknown command /{name}. Type /help.")
        return True
    try:
        entry[0](s, arg)
    except KeyboardInterrupt:
        info("\nCancelled.")
    return True


# ==========================================
# INPUT AND MAIN
# ==========================================

def prompt_text(text: str, code: str) -> str:
    if USE_COLOR and HAS_READLINE:
        return f"\001\033[{code}m\002{text}\001\033[0m\002 "
    return c(text, code) + " "


def read_input(s: Session) -> str:
    line = input(prompt_text("You ›", PURPLE))
    if line.strip() == '"""':
        lines = []
        while True:
            row = input(prompt_text("...", GRAY))
            if row.strip() == '"""':
                break
            lines.append(row)
        return "\n".join(lines).strip()
    while line.endswith("\\"):
        line = line[:-1] + "\n" + input(prompt_text("...", GRAY))
    return line.strip()


def banner(s: Session) -> None:
    print(c("╔══════════════════════════════════════╗", PURPLE))
    print(c("║        NEBULA AI STUDIO  ·  CLI      ║", PURPLE))
    print(c("╚══════════════════════════════════════╝", PURPLE))
    print(f"{c(s.provider, GREEN)} / {s.model} / {s.persona}   {c('/help for commands', GRAY)}")
    if not core.available_provider():
        warn("No API keys found. Use /setkey openai (or nvidia / gemini).")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Nebula AI Studio (terminal)")
    parser.add_argument("prompt", nargs="*", help="one-shot question (omit for interactive mode)")
    parser.add_argument("-p", "--provider", choices=list(core.PROVIDERS))
    parser.add_argument("-m", "--model")
    parser.add_argument("--persona", choices=list(core.PERSONAS))
    parser.add_argument("-c", "--continue", dest="resume", action="store_true",
                        help="continue the latest chat")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    core.load_env()
    s = Session(args)

    if args.resume:
        chats = core.list_chats()
        if chats:
            s.listing = chats
            cmd_load(s, "1")

    piped = "" if sys.stdin.isatty() else sys.stdin.read().strip()
    one_shot = " ".join(args.prompt)
    if one_shot or piped:
        text = f"{one_shot}\n\n{piped}".strip()
        ask(s, text)
        return

    banner(s)
    while True:
        try:
            line = read_input(s)
        except EOFError:
            break
        except KeyboardInterrupt:
            print()
            info("(Ctrl+C) type /exit to quit")
            continue
        if not line:
            continue
        if line.startswith("/"):
            if not handle_command(s, line):
                break
        else:
            ask(s, line)
    s.save()
    info("Goodbye!")


if __name__ == "__main__":
    main()
