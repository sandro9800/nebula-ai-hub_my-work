# AI Knowledge Assistant

A personal RAG (Retrieval-Augmented Generation) application with user authentication, document ownership, and local LLM support via Ollama.

## Features

- **User authentication** with secure password hashing (PBKDF2)
- **Document ownership** - users only see their own documents
- **Multi-format support**: Text, Markdown, PDF upload
- **Intelligent chunking** with configurable overlap
- **Vector search** using sentence-transformers embeddings
- **Local LLM** via Ollama (no API keys needed)
- **Conversation history** with session support
- **Source attribution** - answers cite source documents
- **Web UI** with drag-and-drop upload

## Architecture

```
ai-knowledge-assistant/
├── app/
│   └── main.py          # Flask REST API + web UI
├── kb/
│   └── core.py          # KnowledgeBase: auth, docs, RAG, search
├── templates/
│   └── index.html       # Single-page web UI
├── tests/
│   └── test_kb.py       # Unit tests
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Quick Start

### With Docker (recommended)

```bash
cd side-projects/ai-knowledge-assistant
docker-compose up --build
# Open http://localhost:5000
# First run will pull the Ollama model (llama3.2 by default)
```

### Local Development

```bash
cd side-projects/ai-knowledge-assistant
pip install -r requirements.txt

# Start Ollama separately
ollama serve
ollama pull llama3.2

# Run Flask
python -m app.main
```

## Configuration

| Environment Variable | Default | Description |
|---------------------|---------|-------------|
| `SECRET_KEY` | dev-secret | Flask session secret (change in production!) |
| `KNOWLEDGE_DB` | knowledge.db | SQLite database path |
| `OLLAMA_URL` | http://localhost:11434/api/generate | Ollama API endpoint |
| `OLLAMA_MODEL` | llama3.2 | Model to use for generation |
| `CORS_ORIGINS` | http://localhost:5173 | Allowed CORS origins |

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login
- `POST /api/auth/logout` - Logout
- `GET /api/auth/me` - Current user info

### Documents
- `GET /api/documents` - List user's documents
- `POST /api/documents` - Add document (multipart: title, content, file)
- `DELETE /api/documents/<id>` - Delete document

### Q&A
- `POST /api/ask` - Ask question `{ query, session_id? }`
- `GET /api/history` - Conversation history `?session_id=&limit=`

## Testing

```bash
cd side-projects/ai-knowledge-assistant
pytest tests/ -v
```

## Security

- Passwords hashed with PBKDF2-SHA256 (600k iterations)
- SQLite WAL mode for concurrent access
- Document-level ownership enforcement
- File upload validation (type, size limits)
- HTTP-only, SameSite cookies
- CORS restricted to configured origins

## Deployment Notes

1. **Set `SECRET_KEY`** to a strong random value
2. **Use HTTPS** in production (reverse proxy with TLS)
3. **Configure `CORS_ORIGINS`** for your frontend domain
4. **Run behind a reverse proxy** (nginx, Traefik)
5. **Consider PostgreSQL** for high-concurrency scenarios
6. **GPU support** for Ollama via docker-compose `deploy.resources.reservations.devices`

## License

MIT
