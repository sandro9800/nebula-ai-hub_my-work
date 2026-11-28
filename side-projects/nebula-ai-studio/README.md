# Nebula AI Studio

A desktop GUI and terminal CLI for multi-provider AI chat and image generation.

## Features

- **Chat** with OpenAI, NVIDIA, and Google Gemini with live streaming responses
- Switch provider and model anytime (custom model IDs supported)
- **Personas**: Coder, Teacher, Code Reviewer, Debugger, Translator, Creative Writer, Concise, Custom
- Creativity (temperature) slider, Stop (Esc), Regenerate, Ctrl+N new chat
- Markdown rendering: headings, bold, inline code, highlighted code blocks
- Quick actions: Explain, Find Bugs, Optimize, Add Comments, Write Tests, Summarize
- Attach text/code files, copy last code block, export chats to Markdown
- Saved chat history with search, rename, and delete
- **Image Studio**: style presets, sizes, quality, prompt enhancer, surprise prompts, live preview
- **Gallery** of every generated image with prompts saved
- **Settings**: API keys saved to `.env`, light/dark theme, token limit, custom persona
- **Terminal CLI** with identical features: interactive chat, one-shot, pipes, commands

## Architecture

```
nebula/
├── providers/          # Provider abstraction layer
│   ├── __init__.py     # Base classes (Provider, ModelInfo, ChatMessage, etc.)
│   ├── openai.py       # OpenAI adapter
│   ├── nvidia.py       # NVIDIA adapter
│   ├── gemini.py       # Google Gemini adapter
│   ├── custom.py       # Custom OpenAI-compatible endpoints
│   └── registry.py     # Provider registry/factory
├── storage/            # SQLite persistence
│   └── __init__.py     # Chats, messages, images, settings
├── services/           # Application services
│   └── __init__.py     # Config, Conversation, Image, Provider services
├── gui/                # Desktop GUI (CustomTkinter)
│   └── app.py          # Main window with Chat, Image, Gallery, Settings pages
├── cli/                # Terminal CLI
│   └── main.py         # Interactive terminal with commands
├── core.py             # Service factory and shared utilities
└── __init__.py
```

## Setup

```bash
git clone https://github.com/sandro9800/nebula-ai-studio.git
cd nebula-ai-studio
pip install -r requirements.txt
cp .env.example .env   # Add your API keys
python app.py          # Desktop GUI
python cli.py          # Terminal CLI
```

## Terminal CLI Usage

```bash
python cli.py                    # Interactive chat (colors, streaming, history)
python cli.py -c                 # Continue latest chat
python cli.py "your question"    # One-shot answer
cat main.py | python cli.py "review this code"
```

Inside the terminal app, type `/help`. Commands:
- `/provider`, `/model`, `/persona`, `/temp`
- `/chats` + `/load <id>`, `/new`, `/save`, `/delete`
- `/file <path>`, `/code` (paste from editor)
- `/retry`, `/export <file>`
- `/image <prompt>`, `/gallery`, `/view <id>`
- `/setkey <provider>`, `/quit`

## Configuration

All settings stored in `data/nebula.db` (SQLite):
- Chats and messages
- Generated images with metadata
- User settings (provider, model, persona, temperature, theme, etc.)

API keys stored in `.env` (git-ignored).

## Providers

| Provider | Models | Image Gen |
|----------|--------|-----------|
| OpenAI | gpt-5-nano, gpt-5-mini, gpt-4.1-mini, gpt-4o, gpt-4o-mini | ✅ gpt-image-2 |
| NVIDIA | nemotron-3.5-bolt, kimi-k3.1-pro, llama-3.3-70b, phi-4 | ❌ |
| Google Gemini | gemini-3.8-flash, gemini-3.5-flash, gemini-3.5-pro | ❌ |
| Custom | Any OpenAI-compatible endpoint | ❌ |

## Adding Custom Providers

In Settings page or CLI `/setkey`:
1. Enter provider name, base URL, and API key
2. The provider will appear in the provider list
3. Supports any OpenAI-compatible API (Ollama, LocalAI, vLLM, etc.)

## Development

```bash
# Run tests
python -m pytest tests/

# Type checking
mypy nebula/

# Linting
ruff check nebula/
```

## License

MIT

---

*This is a synchronized copy of the standalone [nebula-ai-studio](https://github.com/sandro9800/nebula-ai-studio) repository. For the latest version, see the main repository.*
