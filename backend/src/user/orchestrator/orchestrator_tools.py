import contextvars

from langchain.tools import tool

from .orchestrator_settings import settings

current_user_id: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "chat_current_user_id", default=None
)


@tool
def retrieve_context(
    query: str,
    threshold: float | None = None,
    top_k: int | None = None,
) -> str:
    """Retrieve permission-filtered context from the RAG index for a user query."""
    from authzed.api.v1 import InsecureClient

    from . import orchestrator_wiring as w

    user_id = current_user_id.get()
    if user_id is None:
        raise ValueError("user_id not set for this request")
    if threshold is None:
        threshold = settings.default_threshold
    if top_k is None:
        top_k = settings.default_top_k
    vector = w.query_encoder.embed_query(text=query)
    candidates = w.vector_search.search(vector, threshold=threshold)
    spice_client = InsecureClient(settings.spicedb_address, settings.spicedb_prefix)
    allowed_docs = w.access_guard.get_allowed_doc_ids(user_id, candidates, spice_client)
    chunk_ids = w.policy_filter.filter(candidates, allowed_docs)
    return w.chunk_fetcher.retrieve_chunks(chunk_ids)


tools = [retrieve_context]
