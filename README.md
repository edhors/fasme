# FASME - Fast Analysis for Small to Medium Companies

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
