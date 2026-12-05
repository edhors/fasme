"""The real app with only the LLM replaced: /chat still does auth, embedding,
vector search, permission checks and chunk fetching.

Run from backend/:  uvicorn --app-dir loadtest stub_app:app --port 8099
"""
import common  # noqa: F401  (puts src/ on the path)

from main import app
from modules.chat.dependencies import get_orchestrator
from modules.chat.orchestrator_tools import retrieve_context


class RetrievalOnly:
    def ask(self, message: str) -> str:
        context = retrieve_context.invoke({"query": message})
        return "stub answer" if context else "no context"


app.dependency_overrides[get_orchestrator] = RetrievalOnly
