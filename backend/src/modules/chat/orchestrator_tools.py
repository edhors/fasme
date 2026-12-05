import contextvars

from langchain.tools import tool

from core.config import settings

current_user_id: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "chat_current_user_id", default=None
)

# Sources retrieved while answering the current request. Tools append to the list
# in place, so it stays visible to the caller even if they run in another context.
current_sources: contextvars.ContextVar[list[dict] | None] = contextvars.ContextVar(
    "chat_current_sources", default=None
)

# The model chooses top_k, so bound how much context one call can pull.
MAX_TOP_K = 10


@tool
def retrieve_context(
    query: str,
    threshold: float | None = None,
    top_k: int | None = None,
) -> str:
    """Retrieve permission-filtered context from the RAG index for a user query."""
    from core import clients as w

    user_id = current_user_id.get()
    if user_id is None:
        raise ValueError("user_id not set for this request")
    if threshold is None:
        threshold = settings.default_threshold
    if top_k is None:
        top_k = settings.default_top_k
    top_k = max(1, min(top_k, MAX_TOP_K))
    # Permissions first, so the search only ever sees documents this user may view.
    allowed_docs = w.access_guard.list_viewable_doc_ids(user_id, w.spice_client)
    if not allowed_docs:
        return ""
    vector = w.query_encoder.embed_query(text=query)
    candidates = w.vector_search.search(vector, allowed_docs, k=top_k, threshold=threshold)
    chunk_ids = w.policy_filter.filter(candidates, allowed_docs, top_k=top_k)
    context, sources = w.chunk_fetcher.retrieve(chunk_ids)
    collected = current_sources.get()
    if collected is not None:
        seen = {s["chunk_id"] for s in collected}
        collected.extend(s for s in sources if s["chunk_id"] not in seen)
    return context


tools = [retrieve_context]
