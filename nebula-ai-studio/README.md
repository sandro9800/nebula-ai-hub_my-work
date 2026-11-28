# Nebula AI Studio

A desktop GUI built from lecture-06: multi-provider AI chat plus image generation in one dark, modern window.

## Features
- **Chat** with OpenAI, NVIDIA and Google Gemini, with live streaming replies
- Switch provider and model any time (the model box accepts custom model IDs)
- **Personas**: Coder, Teacher, Code reviewer, Debugger, Translator, Creative writer, Concise, Custom
- Creativity (temperature) slider, Stop (Esc), Regenerate, Ctrl+N new chat
- Markdown rendering: headings, bold, inline code and highlighted code blocks
- Quick actions: Explain, Find bugs, Optimize, Add comments, Write tests, Summarize
- Attach text/code files, copy the last code block, export chats to Markdown
- Saved chat history with search, rename and delete
- **Image Studio**: style presets, sizes, quality, prompt enhancer, surprise prompts, live preview
- **Gallery** of every generated image with prompts saved alongside
- **Settings**: API keys saved to `.env`, light/dark theme, token limit, custom persona, usage stats

## Setup
```bash
cd side-projects/nebula-ai-studio
pip install -r requirements.txt
cp .env.example .env   # or enter keys in the Settings page
python app.py
```

## Terminal version
```bash
python cli.py                    # interactive chat (colors, streaming, history)
python cli.py -c                 # continue the latest chat
python cli.py "your question"    # one-shot answer
cat main.py | python cli.py "review this code"
```
Inside the terminal app, type `/help`. Highlights: `/provider`, `/model`, `/persona`, `/temp`, `/chats` + `/load`,
`/file <path>`, `/code` + `/savecode`, `/retry`, `/export`, `/image`, `/enhance`, `/style`, `/gallery`, `/view`, `/setkey`.
The terminal and GUI versions share the same chats, images, settings and keys.

## Files
- `cli.py` - the terminal version
- `app.py` - the GUI (customtkinter)
- `core.py` - providers, streaming, storage, image generation (no GUI code)

Chats, images and settings are stored in `data/`, which is git-ignored along with `.env`.
