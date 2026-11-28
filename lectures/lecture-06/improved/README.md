# Lecture 06 - Improved Versions

This directory contains improved, production-ready versions of the lecture-06 scripts.

## Original vs Improved

| Original | Improved | Key Improvements |
|----------|----------|------------------|
| `main.py` | `image_generator.py` | Config class, error handling, async support, logging |
| `main_ai.py` | `chat_assistant.py` | Provider abstraction, streaming, history persistence, CLI framework |

## Original Scripts (Preserved)

The original educational scripts in `../main.py` and `../main_ai.py` are **unchanged** and preserved for learning purposes.

## Improvements Made

### Image Generator (`image_generator.py`)
- **Configuration management** - `ImageConfig` dataclass with validation
- **Error handling** - Custom exceptions, retry logic, graceful degradation
- **Async support** - `asyncio` for non-blocking generation
- **Logging** - Structured logging with levels
- **Type hints** - Full type annotations
- **Resource management** - Context managers for HTTP clients

### Chat Assistant (`chat_assistant.py`)
- **Provider abstraction** - `AIProvider` protocol with OpenAI, NVIDIA, Gemini implementations
- **Conversation persistence** - SQLite storage with history
- **Streaming responses** - Real-time token streaming
- **Command system** - Extensible `/command` framework
- **Configuration** - Pydantic settings with env file support
- **Error handling** - Provider-specific error mapping
- **Testing ready** - Dependency injection for mocking

## Usage

```bash
# Image generation
cd improved
pip install -r requirements.txt
cp .env.example .env  # Add OPENAI_API_KEY
python image_generator.py "A cyberpunk city at night"

# Chat assistant
python chat_assistant.py
# Type /help for commands
```

## Architecture

```
improved/
├── config.py              # Shared configuration (Pydantic)
├── providers/
│   ├── __init__.py        # Provider protocol & registry
│   ├── openai.py          # OpenAI implementation
│   ├── nvidia.py          # NVIDIA implementation
│   └── gemini.py          # Gemini implementation
├── storage/
│   └── conversations.py   # SQLite conversation history
├── image_generator.py     # Improved image CLI
├── chat_assistant.py      # Improved chat CLI
└── requirements.txt
```

## Learning Notes

These improved versions demonstrate:
1. **Separation of concerns** - Config, providers, storage, CLI separated
2. **Dependency inversion** - CLI depends on abstractions, not concrete implementations
3. **Error handling** - Graceful degradation, user-friendly messages
4. **Async/await** - Non-blocking I/O for better UX
5. **Type safety** - Full type hints, mypy-compatible
6. **Extensibility** - Easy to add new providers or commands
