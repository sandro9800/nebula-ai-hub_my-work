# Nebula AI Hub — Sandro Iobidze

Personal learning hub: lecture code, homework, and side projects (Python first, AI projects next).

## Side projects

| Project | What it is |
|---------|------------|
| [`nebula-ai-studio`](side-projects/nebula-ai-studio) | Desktop GUI and terminal app built from lecture-06: multi-provider AI chat (OpenAI, NVIDIA, Gemini) plus an image studio (customtkinter) |
| [`premiummchub`](side-projects/premiummchub.md) | Catalog of Minecraft clients, mods and macros with an admin panel (React, Vite, Vercel) |
| [`py-bank`](side-projects/py-bank.md) | Command-line bank system with SQLite and tests |
| [`ai-knowledge-assistant`](side-projects/ai-knowledge-assistant.md) | RAG assistant: upload documents, ask questions, get answers with sources (Flask, React, Ollama) |
| [`expense-tracker`](side-projects/expense-tracker.md) | Command-line expense tracker with filters, summary and CSV export |
| [`premium-mc-hub`](side-projects/premium-mc-hub) | Minecraft server listing and voting platform (React, Vite, Vercel) |

## Getting started

```bash
git clone https://github.com/sandro9800/nebula-ai-hub_my-work.git
cd nebula-ai-hub_my-work
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

- The root `requirements.txt` covers the lectures and homeworks. Each side project has its own `requirements.txt`, so install those from inside the project folder.
- Lectures that call AI providers (lecture-06 to lecture-10) read their API keys from a local `.env` file, which is git-ignored. Copy `.env.example` where one exists and fill in your keys.

## Structure

```
nebula-ai-hub_my-work/
├── README.md
├── .gitignore
├── requirements.txt
├── homeworks/          # assignments, one folder per homework (hw-01, hw-02, hw-03)
│   ├── README.md       # table of all homeworks
│   ├── _template/
│   ├── hw-01/          # online store order system
│   ├── hw-02/          # week 2: strings, lists, tuples, sets, while
│   └── hw-03/          # week 3: LeetCode problems
├── lectures/           # lecture code + notes, one folder per lecture
│   ├── README.md       # table of all lectures
│   ├── _template/
│   └── lecture-01/ ... lecture-10/
├── side-projects/      # personal projects (a code folder, or a page that links to its own repo)
│   ├── README.md       # table of all projects
│   ├── nebula-ai-studio/
│   ├── premium-mc-hub/
│   ├── premiummchub.md
│   ├── py-bank.md
│   ├── ai-knowledge-assistant.md
│   └── expense-tracker.md
├── docs/               # roadmap, conventions, learning log, weekly check rules
└── resources/          # cheatsheets, books, links, materials from the hub (by week)
```

## Conventions

- Folder names: lowercase, zero-padded numbers, hyphens (`lecture-01`, `hw-03`, `my-project`).
- Python files: `snake_case.py`, simple flat scripts with short explanatory comments.
- Start new work by copying the matching `_template` folder.
- Every new lecture, homework or side project gets a row in the table of its folder's `README.md`.
- Never commit secrets (`.env`, API keys, real passwords). Commit a `.env.example` instead.

See [`docs/conventions.md`](docs/conventions.md) for the full list.
