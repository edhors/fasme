# FASME - Fast Agentic Search for Modern Enterprises

## Running the backend

Requires SpiceDB (see `docs/`) and a Chroma server.

```bash
cd backend
python -m venv .venv && .venv/bin/pip install -r requirements.txt

# Chroma (host/port are CHAT_CHROMA_IP / CHAT_CHROMA_PORT in backend/.env, default port 8123)
.venv/bin/chroma run --path chroma_data --port 8123

# API
cd src && ../.venv/bin/uvicorn main:app --port 8000
```

Interactive API docs: http://localhost:8000/docs

## Frontend
With the API running:

```bash
cd frontend-v3 && npm install && npm run dev   # http://localhost:5173
```

## Users
Create the first user and make them an admin (from `backend/src`):

```bash
../.venv/bin/python -m modules.auth.create_user <user_id>
../.venv/bin/python -m modules.permissions.grant_admin <user_id>
```

Admins then manage accounts through `POST /users`, `GET /users` and `PATCH /users/{user_id}`,
and see a user's roles and clearances with `GET /permissions/users/{user_id}`. `GET /auth/me`
returns the signed-in user and whether they are an admin.

## Local model fallback
If the external LLM fails, chat can switch to a local model served by Ollama.

```bash
docker run -d --name fasme-ollama --restart unless-stopped -p 127.0.0.1:11434:11434 \
  -v fasme_ollama:/root/.ollama ollama/ollama
docker exec fasme-ollama ollama pull qwen2.5:3b
```

Then set `CHAT_FALLBACK_ENABLED=true` in `backend/.env`. Optional: `CHAT_FALLBACK_MODEL`,
`CHAT_OLLAMA_BASE_URL`, `CHAT_LLM_TIMEOUT_SECONDS`, `CHAT_LLM_MAX_RETRIES`.
Embeddings already run locally.
