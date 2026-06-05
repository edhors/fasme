from authzed.api.v1 import InsecureClient

from shared.access_guard.access_guard import AccessGuard
from shared.ingestion.query_encoder import QueryEncoder
from user.policy_filter.chunk_fetcher import PolicyFilterChunkFetcher
from user.policy_filter.policy_filter import PolicyFilter
from user.response.response_provider import ResponseProvider
from user.vector_search.vector_search import VectorSearch

from .orchestrator import Orchestrator
from .orchestrator_settings import settings

_WIRED = (
    "query_encoder_provider",
    "query_encoder",
    "vector_store",
    "vector_search",
    "spice_client",
    "access_guard",
    "policy_filter",
    "chunk_fetcher",
    "chroma_client",
)


def __getattr__(name: str):
    if name in _WIRED:
        from . import orchestrator_wiring as w

        return getattr(w, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "Orchestrator",
    "ResponseProvider",
    "settings",
    "InsecureClient",
    "QueryEncoder",
    "query_encoder_provider",
    "query_encoder",
    "vector_search",
    "spice_client",
    "access_guard",
    "policy_filter",
    "chunk_fetcher",
    "VectorSearch",
    "AccessGuard",
    "PolicyFilter",
    "PolicyFilterChunkFetcher",
]
