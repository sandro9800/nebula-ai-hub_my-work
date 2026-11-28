#!/usr/bin/env python3
"""Improved Chat Assistant - Lecture 06.

A production-ready multi-provider chat CLI with conversation persistence,
streaming responses, and extensible command system.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
import uuid
from pathlib import Path
from typing import Optional

from providers import get_provider, get_all_providers, register_provider
from providers.openai import OpenAIProvider
from providers.nvidia import NVIDIAProvider
from providers.gemini import GeminiProvider
from storage.conversations import ConversationStorage
from config import get_chat_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# Register providers
register_provider(OpenAIProvider())
register_provider(NVIDIAProvider())
register_provider(GeminiProvider())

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


class ChatSession:
    """Manages a chat session with history and streaming."""

    def __init__(
        self,
        provider_id: str,
        model: str,
        persona: str,
        temperature: float,
        max_tokens: int,
        system_prompt: str,
        storage: ConversationStorage,
        session_id: str | None = None,
    ):
        self.provider_id = provider_id
        self.model = model
        self.persona = persona
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.system_prompt = system_prompt
        self.storage = storage
        self.session_id = session_id or str(uuid.uuid4())
        self.conversation_id: str | None = None
        self.messages: list = []

    def get_provider(self):
        provider = get_provider(self.provider_id)
        if not provider:
            raise RuntimeError(f"Provider '{self.provider_id}' not found")
        return provider

    async def initialize(self, resume: bool = False) -> None:
        """Initialize or resume conversation."""
        if resume:
            convs = self.storage.list_conversations(self.session_id, limit=1)
            if convs:
                conv = convs[0]
                self.conversation_id = conv["id"]
                self.provider_id = conv["provider"]
                self.model = conv["model"]
                self.system_prompt = conv.get("system_prompt", self.system_prompt)
                self.messages = conv["messages"]
                logger.info(f"Resumed conversation {self.conversation_id[:8]}")
                return
        
        # New conversation
        self.conversation_id = self.storage.create_conversation(
            session_id=self.session_id,
            provider=self.provider_id,
            model=self.model,
            system_prompt=self.system_prompt,
        )
        logger.info(f"Started new conversation {self.conversation_id[:8]}")

    async def send(self, user_message: str) -> str:
        """Send a message and get streaming response."""
        from providers import ChatMessage, ChatRequest
        
        # Add user message
        self.messages.append(ChatMessage(role="user", content=user_message))
        self.storage.add_message(self.conversation_id, "user", user_message)
        
        provider = self.get_provider()
        request = ChatRequest(
            messages=self.messages,
            model=self.model,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            system_prompt=self.system_prompt,
        )
        
        # Stream response
        print(f"\n{self.model} ", end="", flush=True)
        full_response = []
        try:
            async for chunk in provider.stream_chat(request):
                print(chunk, end="", flush=True)
                full_response.append(chunk)
            print()  # Newline after streaming
        except KeyboardInterrupt:
            print("\n[Interrupted]")
            raise
        except Exception as e:
            logger.error(f"Stream error: {e}")
            raise
        
        response_text = "".join(full_response)
        
        # Save assistant response
        self.messages.append(ChatMessage(role="assistant", content=response_text))
        self.storage.add_message(self.conversation_id, "assistant", response_text)
        
        return response_text

    def save(self) -> None:
        """Persist current state."""
        if self.conversation_id:
            self.storage.replace_messages(self.conversation_id, self.messages)
            self.storage.update_conversation(self.conversation_id)


def print_help() -> None:
    print("""
Commands:
  /help              Show this help
  /provider          Select provider
  /model             Select model
  /persona           Select persona
  /temp              Set temperature
  /sessions          List conversation sessions
  /load <id>         Load conversation by ID
  /new               Start new conversation
  /save              Save current conversation
  /delete <id>       Delete conversation
  /file <path>       Attach file content
  /retry             Regenerate last response
  /export <file>     Export conversation to markdown
  /quit              Exit
""")


async def cmd_provider(session: ChatSession) -> None:
    providers = get_all_providers()
    for i, p in enumerate(providers, 1):
        current = " *" if p.provider_id == session.provider_id else ""
        print(f"  {i}. {p.label}{current}")
    choice = input("Choose provider: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(providers):
        session.provider_id = providers[int(choice) - 1].provider_id
        session.model = providers[int(choice) - 1].list_models()[0].id
        await session.initialize()
        print(f"Switched to {providers[int(choice) - 1].label} ({session.model})")


async def cmd_model(session: ChatSession) -> None:
    provider = session.get_provider()
    models = provider.list_models()
    for i, m in enumerate(models, 1):
        current = " *" if m.id == session.model else ""
        print(f"  {i}. {m.id}{current}")
    choice = input("Choose model: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(models):
        session.model = models[int(choice) - 1].id
        await session.initialize()
        print(f"Model set to {session.model}")


async def cmd_persona(session: ChatSession) -> None:
    for i, name in enumerate(PERSONAS.keys(), 1):
        current = " *" if name == session.persona else ""
        print(f"  {i}. {name}{current}")
    choice = input("Choose persona: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(PERSONAS):
        session.persona = list(PERSONAS.keys())[int(choice) - 1]
        session.system_prompt = PERSONAS.get(session.persona, "")
        await session.initialize()
        print(f"Persona set to {session.persona}")


async def cmd_temp(session: ChatSession) -> None:
    try:
        val = float(input(f"Temperature (0.0-2.0) [{session.temperature}]: ").strip() or session.temperature)
        if 0 <= val <= 2:
            session.temperature = val
            print(f"Temperature set to {val}")
        else:
            print("Value out of range")
    except ValueError:
        print("Invalid number")


async def cmd_sessions(storage: ConversationStorage) -> None:
    convs = storage.list_conversations(limit=20)
    if not convs:
        print("No saved conversations")
        return
    for conv in convs:
        print(f"  {conv['id'][:8]}  {conv['session_id']}  {conv['provider']}/{conv['model']}  {conv['updated_at'][:19]}")


async def cmd_load(session: ChatSession, conv_id: str, storage: ConversationStorage) -> None:
    conv = storage.get_conversation(conv_id)
    if conv:
        session.conversation_id = conv["id"]
        session.session_id = conv["session_id"]
        session.provider_id = conv["provider"]
        session.model = conv["model"]
        session.system_prompt = conv.get("system_prompt", "")
        session.messages = conv["messages"]
        print(f"Loaded conversation {conv_id[:8]}")
    else:
        print("Conversation not found")


async def cmd_new(session: ChatSession) -> None:
    session.session_id = str(uuid.uuid4())
    await session.initialize()
    print("New conversation started")


async def cmd_save(session: ChatSession) -> None:
    session.save()
    print("Conversation saved")


async def cmd_delete(storage: ConversationStorage, conv_id: str) -> None:
    if storage.delete_conversation(conv_id):
        print("Conversation deleted")
    else:
        print("Conversation not found")


async def cmd_retry(session: ChatSession) -> None:
    # Remove last assistant message
    if session.messages and session.messages[-1].role == "assistant":
        session.messages.pop()
    # Find last user message
    for msg in reversed(session.messages):
        if msg.role == "user":
            await session.send(msg.content)
            break


async def cmd_export(session: ChatSession, filename: str) -> None:
    try:
        with open(filename, "w") as f:
            f.write(f"# Conversation {session.conversation_id[:8]}\n\n")
            for msg in session.messages:
                role = "User" if msg.role == "user" else "Assistant"
                f.write(f"## {role}\n\n{msg.content}\n\n")
        print(f"Exported to {filename}")
    except Exception as e:
        print(f"Export failed: {e}")


async def cmd_file(session: ChatSession, filepath: str) -> None:
    try:
        content = Path(filepath).read_text(encoding="utf-8")
        session.messages.append(ChatMessage(role="user", content=f"File: {filepath}\n\n{content}"))
        print(f"Attached {filepath}")
    except Exception as e:
        print(f"Error: {e}")


async def run_interactive(session: ChatSession, storage: ConversationStorage) -> None:
    """Run the interactive chat loop."""
    print("""
╔══════════════════════════════════════╗
║     Improved Chat Assistant          ║
║   Type /help for commands            ║
╚══════════════════════════════════════╝
""")
    print(f"Provider: {session.provider_id}  Model: {session.model}  Persona: {session.persona}")
    
    while True:
        try:
            user_input = input("\n> ").strip()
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
                print_help()
            elif cmd == "/provider":
                await cmd_provider(session)
            elif cmd == "/model":
                await cmd_model(session)
            elif cmd == "/persona":
                await cmd_persona(session)
            elif cmd == "/temp":
                await cmd_temp(session)
            elif cmd == "/sessions":
                await cmd_sessions(storage)
            elif cmd == "/load":
                await cmd_load(session, arg, storage)
            elif cmd == "/new":
                await cmd_new(session)
            elif cmd == "/save":
                await cmd_save(session)
            elif cmd == "/delete":
                await cmd_delete(storage, arg)
            elif cmd == "/file":
                await cmd_file(session, arg)
            elif cmd == "/retry":
                await cmd_retry(session)
            elif cmd == "/export":
                await cmd_export(session, arg or "conversation.md")
            else:
                print(f"Unknown command: {cmd}")
        else:
            try:
                await session.send(user_input)
            except KeyboardInterrupt:
                print("\n[Interrupted]")
            except Exception as e:
                logger.error(f"Error: {e}")
                print(f"Error: {e}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Improved Chat Assistant - Lecture 06",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python chat_assistant.py                    # Interactive chat
  python chat_assistant.py -c                 # Continue latest conversation
  python chat_assistant.py "your question"    # One-shot answer
  cat file.py | python chat_assistant.py "review this code"
        """,
    )
    parser.add_argument("-c", "--continue", dest="continue_chat", action="store_true",
                        help="Continue the latest conversation")
    parser.add_argument("-p", "--provider", help="Provider (openai, nvidia, gemini)")
    parser.add_argument("-m", "--model", help="Model ID")
    parser.add_argument("--persona", help="Persona (Coder, Teacher, etc.)")
    parser.add_argument("--temp", type=float, help="Temperature (0.0-2.0)")
    parser.add_argument("--session", help="Session ID to resume")
    parser.add_argument("prompt", nargs="*", help="One-shot prompt")
    return parser


async def one_shot(session: ChatSession, prompt: str) -> int:
    """One-shot mode: send prompt and exit."""
    try:
        await session.send(prompt)
        return 0
    except Exception as e:
        logger.error(str(e))
        return 1


async def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    
    config = get_chat_config()
    storage = ConversationStorage(config.history_db)
    
    # Initialize session
    provider_id = args.provider or config.default_provider
    model = args.model or config.default_model
    persona = args.persona or "Coder"
    temperature = args.temp if args.temp is not None else config.temperature
    max_tokens = config.max_tokens
    system_prompt = PERSONAS.get(persona, "") if persona != "Custom" else config.system_prompt
    session_id = args.session
    
    session = ChatSession(
        provider_id=provider_id,
        model=model,
        persona=persona,
        temperature=temperature,
        max_tokens=max_tokens,
        system_prompt=system_prompt,
        storage=storage,
        session_id=session_id,
    )
    
    # Handle piped input
    piped_input = ""
    if not sys.stdin.isatty():
        piped_input = sys.stdin.read().strip()
    
    await session.initialize(resume=args.continue_chat)
    
    # One-shot mode
    if args.prompt:
        prompt = " ".join(args.prompt)
        if piped_input:
            prompt = f"{prompt}:\n\n{piped_input}"
        return await one_shot(session, prompt)
    
    # Continue latest
    if args.continue_chat:
        convs = storage.list_conversations(limit=1)
        if convs:
            await cmd_load(session, convs[0]["id"], storage)
        else:
            print("No conversations to continue")
    
    # Interactive mode
    try:
        await run_interactive(session, storage)
    finally:
        session.save()
        storage.close()
    
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
