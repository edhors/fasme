# FASME: Fast Agentic Search for Modern Enterprises

**Ask questions about your company's documents and get answers with the passage that proves them. Each person only gets answers from documents they are allowed to see.**

FASME is a prototype of permission-aware retrieval-augmented generation (RAG): a React web app on a FastAPI backend, with Chroma for vector search, SpiceDB for permissions and a configurable LLM.

## Features

- **Permissions applied before search.** SpiceDB resolves which documents a user may view, and only those are searched.
- **Three-part access rule.** A document is visible only to someone with its department role **and** its project role **and** its clearance level.
- **Answers with evidence.** The passages behind an answer are shown next to it.
- **Admin console.** Upload PDF, DOCX, Markdown and text files, and manage people and their access.
- **Your choice of model.** Gemini by default; OpenAI, Anthropic, Mistral and others can be configured. An optional local model (Ollama) takes over if the external one fails.
- **Local embeddings** by default.
- **English and Arabic** interface.

## How it works

```mermaid
flowchart LR
    UI[React app] -->|question + sign-in token| API[FastAPI]
    API --> Agent[Agent]
    Agent -->|which documents may this user view?| Spice[(SpiceDB)]
    Agent -->|search only those documents| Chroma[(Chroma)]
    Agent <-->|question and retrieved passages| LLM[LLM]
    API -->|answer + sources| UI
```

With an external model, the question and the retrieved passages are sent to that provider.

## Getting started

### Prerequisites

- Python 3.12
- Node.js 18 or newer
- Docker with Compose
- An API key for an LLM provider (Google Gemini by default)

Run the commands below from the repository root unless a step says otherwise.

### 1. Install the backend

```bash
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### 2. Configure it

Create `backend/.env`:

```bash
# At least 32 random characters, for example from: openssl rand -hex 32
CHAT_JWT_SECRET=
# Must match SpiceDB's preshared key
CHAT_SPICEDB_TOKEN=test
GOOGLE_API_KEY=your-api-key
```

To use another provider, set `CHAT_PROVIDER_TYPE`, `CHAT_MODEL` and that provider's key, for example:

```bash
CHAT_PROVIDER_TYPE=openai
CHAT_MODEL=gpt-4o-mini
OPENAI_API_KEY=your-api-key
```

### 3. Start SpiceDB and Chroma

```bash
docker compose -f docs/spicedb/docker-compose.yml up -d
```

This setup is for local development: it uses the key `test` and publishes SpiceDB's ports. See the [SpiceDB guide](docs/spicedb/spicedb-setup.md).

In its own terminal:

```bash
cd backend
.venv/bin/chroma run --path chroma_data --port 8123
```

The backend finds Chroma through `CHAT_CHROMA_IP` and `CHAT_CHROMA_PORT` (default `localhost:8123`).

### 4. Set up permissions and the first admin

```bash
cd backend/src
../.venv/bin/python -m modules.permissions.apply_schema      # arguments: [address] [key], default localhost:50051 test
../.venv/bin/python -m modules.auth.create_user <user_id>    # asks for a password
../.venv/bin/python -m modules.permissions.grant_admin <user_id>
```

`apply_schema` replaces the whole SpiceDB schema, so only point it at an instance used by FASME.

### 5. Run the API

```bash
cd backend/src
../.venv/bin/uvicorn main:app --port 8000
```

Interactive API docs are at http://localhost:8000/docs. The first start downloads the embedding model.

### 6. Run the frontend

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and sign in as the admin you created. More in the [frontend README](frontend/README.md).

## Managing users

Admins manage accounts in the console, or through `POST /users`, `GET /users` and `PATCH /users/{user_id}`. `GET /permissions/users/{user_id}` shows a user's roles and clearances, and `GET /auth/me` returns the signed-in user and whether they are an admin.

Being an admin does not by itself grant access to documents. Admins also need the matching roles and clearance to get answers from them.

## Local model fallback

If the external LLM fails, chat can switch to a local model served by Ollama.

```bash
docker run -d --name fasme-ollama --restart unless-stopped -p 127.0.0.1:11434:11434 \
  -v fasme_ollama:/root/.ollama ollama/ollama
docker exec fasme-ollama ollama pull qwen2.5:3b
```

Then set `CHAT_FALLBACK_ENABLED=true` in `backend/.env`. Optional: `CHAT_FALLBACK_MODEL`, `CHAT_OLLAMA_BASE_URL`, `CHAT_LLM_TIMEOUT_SECONDS`, `CHAT_LLM_MAX_RETRIES`.

## Tests

The default tests need no running services. See the [test guide](backend/tests/README.md).

```bash
cd backend
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/pytest
```

## Project layout

| Path | Contents |
|---|---|
| `backend/src` | API: auth, chat, documents, ingestion, permissions, retrieval |
| `backend/tests` | Test suite |
| `backend/eval` | Evaluation scripts |
| `backend/loadtest` | Load and security testing |
| `frontend` | React web app |
| `docs` | SpiceDB setup |

## Status

FASME is a prototype and has not been hardened for production use.

## License

[MIT](LICENSE)
