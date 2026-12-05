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

## Users
Create the first user and make them an admin (from `backend/src`):

```bash
../.venv/bin/python -m modules.auth.create_user <user_id>
../.venv/bin/python -m modules.permissions.grant_admin <user_id>
```

Admins then manage accounts through `POST /users`, `GET /users` and `PATCH /users/{user_id}`.
