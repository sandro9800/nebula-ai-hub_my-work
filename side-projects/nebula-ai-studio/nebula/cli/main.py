"""Nebula AI Studio - Terminal CLI."""

from __future__ import annotations

import argparse
import getpass
import os
import re
import sys
import threading
import time
from pathlib import Path
from typing import Optional

from ..core import load_env, create_services
from ..providers import Provider, ChatMessage, ChatRequest
from ..providers.registry import registry
from ..services import ConversationState

try:
    import readline  # noqa: F401
    HAS_READLINE = True
except ImportError:
    HAS_READLINE = False

USE_COLOR = sys.stdout.isatty() and os.getenv("NO_COLOR") is None
if USE_COLOR and os.name == "nt":
    os.system("")  # Enable ANSI on Windows 10+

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
    """Print one line with light Markdown styling. Returns new in_code state."""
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
        self.config, self.conversation, self.images, self.providers = create_services()
        self.settings = self.config.get_all()
        
        self.provider_id = args.provider or self.settings["provider"]
        if args.model:
            self.model = args.model
        elif args.provider and args.provider != self.settings["provider"]:
            provider = self.providers.get_provider(args.provider)
            self.model = provider.list_models()[0].id if provider else self.settings["model"]
        else:
            self.model = self.settings["model"]
        
        self.persona = args.persona or self.settings["persona"]
        self.temp = float(self.settings["temperature"])
        self.chat: Optional[ConversationState] = None
        self.autoopen = True
        self.new_chat()

    def new_chat(self) -> None:
        self.chat = self.conversation.new_chat(
            provider_id=self.provider_id,
            model=self.model,
            persona=self.persona,
        )

    def system_prompt(self) -> str:
        if self.persona == "Custom":
            return self.settings.get("custom_prompt", "")
        return PERSONAS.get(self.persona, "")

    def save_settings(self) -> None:
        self.config.update(
            provider=self.provider_id,
            model=self.model,
            persona=self.persona,
            temperature=self.temp,
        )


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


# ==========================================
# CHAT
# ==========================================

def stream_reply(session: Session) -> None:
    provider = session.providers.get_provider(session.provider_id)
    if not provider:
        warn(f"Provider '{session.provider_id}' not found")
        return

    session.chat.provider_id = session.provider_id
    session.chat.model = session.model
    session.chat.persona = session.persona
    
    stop = threading.Event()
    buf = []
    pending = ""
    in_code = False
    
    print(c(f"\n{session.model}", GREEN + ";1"))
    
    try:
        request = ChatRequest(
            messages=session.chat.messages,
            model=session.model,
            temperature=session.temp,
            max_tokens=int(session.settings["max_tokens"]),
            system_prompt=session.system_prompt(),
        )
        
        for piece in provider.stream_chat(request):
            buf.append(piece)
            pending += piece
            while "\n" in pending:
                line, pending = pending.split("\n", 1)
                in_code = print_line(line, in_code)
        
        if pending:
            in_code = print_line(pending, in_code)
        
        full = "".join(buf)
        if full:
            session.chat.messages.append(ChatMessage(role="assistant", content=full))
            session.conversation.save_chat(session.chat)
            
    except KeyboardInterrupt:
        print(c("\n[Interrupted]", RED))
    except Exception as e:
        warn(str(e))


def one_shot(session: Session, prompt: str) -> int:
    provider = session.providers.get_provider(session.provider_id)
    if not provider:
        warn(f"Provider '{session.provider_id}' not found")
        return 1

    request = ChatRequest(
        messages=[ChatMessage(role="user", content=prompt)],
        model=session.model,
        temperature=session.temp,
        max_tokens=int(session.settings["max_tokens"]),
        system_prompt=session.system_prompt(),
    )

    try:
        with Spinner("Thinking..."):
            response = provider.chat(request)
        print(response.content)
        return 0
    except Exception as e:
        warn(str(e))
        return 1


# ==========================================
# COMMANDS
# ==========================================

def cmd_help() -> None:
    print(c("""
Commands:
  /help              Show this help
  /provider          Select provider
  /model             Select model
  /persona           Select persona
  /temp              Set temperature
  /chats             List saved chats
  /load <id>         Load chat by ID
  /new               Start new chat
  /save              Save current chat
  /delete <id>       Delete chat
  /file <path>       Attach file content
  /code              Paste code from editor (Ctrl+D to end)
  /retry             Regenerate last response
  /export <file>     Export chat to markdown
  /image <prompt>    Generate image
  /gallery           List generated images
  /view <id>         View image
  /setkey <provider> Set API key
  /quit              Exit
""", GRAY))


def cmd_provider(session: Session) -> None:
    providers = session.providers.get_all_providers()
    for i, p in enumerate(providers, 1):
        current = " *" if p.provider_id == session.provider_id else ""
        print(f"  {i}. {p.label}{current}")
    choice = input("Choose provider: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(providers):
        session.provider_id = providers[int(choice) - 1].provider_id
        provider = session.providers.get_provider(session.provider_id)
        session.model = provider.list_models()[0].id
        session.new_chat()
        info(f"Switched to {providers[int(choice) - 1].label} ({session.model})")


def cmd_model(session: Session) -> None:
    provider = session.providers.get_provider(session.provider_id)
    if not provider:
        warn("Provider not found")
        return
    models = provider.list_models()
    for i, m in enumerate(models, 1):
        current = " *" if m.id == session.model else ""
        print(f"  {i}. {m.id}{current}")
    choice = input("Choose model: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(models):
        session.model = models[int(choice) - 1].id
        session.new_chat()
        info(f"Model set to {session.model}")


def cmd_persona(session: Session) -> None:
    for i, name in enumerate(PERSONAS.keys(), 1):
        current = " *" if name == session.persona else ""
        print(f"  {i}. {name}{current}")
    choice = input("Choose persona: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(PERSONAS):
        session.persona = list(PERSONAS.keys())[int(choice) - 1]
        session.new_chat()
        info(f"Persona set to {session.persona}")


def cmd_temp(session: Session) -> None:
    try:
        val = float(input(f"Temperature (0.0-2.0) [{session.temp}]: ").strip() or session.temp)
        if 0 <= val <= 2:
            session.temp = val
            info(f"Temperature set to {val}")
        else:
            warn("Value out of range")
    except ValueError:
        warn("Invalid number")


def cmd_chats(session: Session) -> None:
    chats = session.conversation.list_chats()
    if not chats:
        info("No saved chats")
        return
    for chat in chats:
        marker = " *" if session.chat and chat["id"] == session.chat.chat_id else ""
        print(f"  {chat['id'][:8]}  {chat['title']}{marker}")


def cmd_load(session: Session, chat_id: str) -> None:
    state = session.conversation.load_chat(chat_id)
    if state:
        session.chat = state
        session.provider_id = state.provider_id
        session.model = state.model
        session.persona = state.persona
        session.temp = state.temperature
        info(f"Loaded chat {chat_id[:8]}")
    else:
        warn("Chat not found")


def cmd_delete(session: Session, chat_id: str) -> None:
    if session.conversation.delete_chat(chat_id):
        info("Chat deleted")
        if session.chat and session.chat.chat_id == chat_id:
            session.new_chat()
    else:
        warn("Chat not found")


def cmd_export(session: Session, filename: str) -> None:
    if not session.chat:
        warn("No active chat")
        return
    try:
        with open(filename, "w") as f:
            f.write(f"# {session.chat.chat_id[:8]}\n\n")
            for msg in session.chat.messages:
                role = "User" if msg.role == "user" else "Assistant"
                f.write(f"## {role}\n\n{msg.content}\n\n")
        info(f"Exported to {filename}")
    except Exception as e:
        warn(str(e))


def cmd_image(session: Session, prompt: str) -> None:
    try:
        with Spinner("Generating image..."):
            image_id, path = session.images.generate(
                prompt=prompt,
                provider_id="openai",
            )
        info(f"Generated: {path}")
    except Exception as e:
        warn(str(e))


def cmd_gallery(session: Session) -> None:
    images = session.images.list_images(20)
    if not images:
        info("No images generated")
        return
    for img in images:
        print(f"  {img['id'][:8]}  {img['prompt'][:50]}...  ({img['model']} {img['size']} {img['quality']})")


def cmd_setkey(session: Session, provider_id: str) -> None:
    provider = session.providers.get_provider(provider_id)
    if not provider:
        warn(f"Unknown provider: {provider_id}")
        return
    key = getpass.getpass(f"Enter {provider.label} API key: ").strip()
    if key:
        env_var = f"{provider_id.upper()}_API_KEY"
        os.environ[env_var] = key
        # Update .env
        from ..core import ENV_FILE
        lines = []
        if ENV_FILE.exists():
            lines = ENV_FILE.read_text().splitlines()
        found = False
        for i, line in enumerate(lines):
            if line.startswith(f"{env_var}="):
                lines[i] = f"{env_var}={key}"
                found = True
                break
        if not found:
            lines.append(f"{env_var}={key}")
        ENV_FILE.write_text("\n".join(lines) + "\n")
        registry.register_defaults()
        info(f"{provider.label} key saved")


# ==========================================
# MAIN
# ==========================================

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Nebula AI Studio - Terminal version",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m nebula.cli                    # Interactive chat
  python -m nebula.cli -c                 # Continue latest chat
  python -m nebula.cli "question"         # One-shot answer
  cat file.py | python -m nebula.cli "review"
        """,
    )
    parser.add_argument("-c", "--continue", dest="continue_chat", action="store_true",
                        help="Continue the latest chat")
    parser.add_argument("-p", "--provider", help="Provider (openai, nvidia, gemini)")
    parser.add_argument("-m", "--model", help="Model ID")
    parser.add_argument("--persona", help="Persona (Coder, Teacher, etc.)")
    parser.add_argument("prompt", nargs="*", help="One-shot prompt")
    return parser.parse_args()


def main() -> int:
    load_env()
    args = parse_args()
    
    session = Session(args)
    
    # Handle piped input
    piped_input = ""
    if not sys.stdin.isatty():
        piped_input = sys.stdin.read().strip()
    
    # One-shot mode
    if args.prompt:
        prompt = " ".join(args.prompt)
        if piped_input:
            prompt = f"{prompt}:\n\n{piped_input}"
        return one_shot(session, prompt)
    
    # Continue latest chat
    if args.continue_chat:
        chats = session.conversation.list_chats()
        if chats:
            cmd_load(session, chats[0]["id"])
        else:
            info("No chats to continue")
    
    # Interactive mode
    print(c("""
╔══════════════════════════════════════╗
║     Nebula AI Studio - Terminal      ║
║   Type /help for commands            ║
╚══════════════════════════════════════╝
""", PURPLE + ";1"))
    
    print(c(f"Provider: {session.provider_id}  Model: {session.model}  Persona: {session.persona}", GRAY))
    
    while True:
        try:
            user_input = input(c("\n> ", PURPLE)).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        
        if not user_input:
            continue
        
        if user_input.startswith("/"):
            parts = user_input.split(maxsplit=1)
            cmd = parts[0].lower()
            arg = parts[1] if len(parts) > 1 else ""
            
            if cmd in ("/quit", "/exit", "/q"):
                break
            elif cmd == "/help":
                cmd_help()
            elif cmd == "/provider":
                cmd_provider(session)
            elif cmd == "/model":
                cmd_model(session)
            elif cmd == "/persona":
                cmd_persona(session)
            elif cmd == "/temp":
                cmd_temp(session)
            elif cmd == "/chats":
                cmd_chats(session)
            elif cmd == "/load":
                cmd_load(session, arg)
            elif cmd == "/new":
                session.new_chat()
                info("New chat started")
            elif cmd == "/save":
                session.conversation.save_chat(session.chat)
                info("Chat saved")
            elif cmd == "/delete":
                cmd_delete(session, arg)
            elif cmd == "/file":
                try:
                    content = Path(arg).read_text(encoding="utf-8")
                    session.chat.messages.append(ChatMessage(role="user", content=f"File: {arg}\n\n{content}"))
                    info(f"Attached {arg}")
                except Exception as e:
                    warn(str(e))
            elif cmd == "/code":
                info("Paste code (Ctrl+D to finish):")
                lines = []
                try:
                    while True:
                        lines.append(input())
                except EOFError:
                    pass
                code = "\n".join(lines)
                if code:
                    session.chat.messages.append(ChatMessage(role="user", content=f"Code:\n```\n{code}\n```"))
                    info("Code added to chat")
            elif cmd == "/retry":
                if session.chat.messages and session.chat.messages[-1].role == "assistant":
                    session.chat.messages.pop()
                for msg in reversed(session.chat.messages):
                    if msg.role == "user":
                        stream_reply(session)
                        break
            elif cmd == "/export":
                cmd_export(session, arg or "chat.md")
            elif cmd == "/image":
                cmd_image(session, arg or input("Prompt: ").strip())
            elif cmd == "/gallery":
                cmd_gallery(session)
            elif cmd == "/setkey":
                cmd_setkey(session, arg or input("Provider: ").strip())
            else:
                warn(f"Unknown command: {cmd}")
        else:
            if piped_input:
                user_input = f"{user_input}:\n\n{piped_input}"
                piped_input = ""
            session.chat.messages.append(ChatMessage(role="user", content=user_input))
            stream_reply(session)
    
    session.save_settings()
    return 0


if __name__ == "__main__":
    sys.exit(main())