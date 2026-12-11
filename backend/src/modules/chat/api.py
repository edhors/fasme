from fastapi import APIRouter, Depends

from modules.auth.dependencies import get_current_user_id
from modules.chat.dependencies import get_orchestrator
from modules.chat.orchestrator import Orchestrator, is_no_answer
from modules.chat.orchestrator_tools import current_sources, current_user_id
from shared.schemas.chat_schema import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])


# Sync handler: FastAPI runs it in a worker thread, so the contextvar set here
# is visible to the agent's tool calls in the same request.
@router.post("", response_model=ChatResponse)
def chat(
    body: ChatRequest,
    user_id: str = Depends(get_current_user_id),
    orchestrator: Orchestrator = Depends(get_orchestrator),
) -> ChatResponse:
    token = current_user_id.set(user_id)
    sources: list[dict] = []
    sources_token = current_sources.set(sources)
    try:
        answer = orchestrator.ask(body.message)
        # Passages are collected during the search; without an answer they support nothing.
        return ChatResponse(answer=answer, sources=[] if is_no_answer(answer) else sources)
    finally:
        current_sources.reset(sources_token)
        current_user_id.reset(token)
