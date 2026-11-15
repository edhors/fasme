from functools import lru_cache

from shared.ingestion.ingestion_indexer import IngestionIndexer
from shared.ingestion.ingestion_text_chunker import IngestionTextChunker
from shared.ingestion.query_encoder import QueryEncoder
from shared.ingestion.query_encoder_provider import QueryEncoderProvider


@lru_cache
def get_chunker() -> IngestionTextChunker:
    return IngestionTextChunker()


@lru_cache
def get_indexer() -> IngestionIndexer:
    from user.orchestrator import orchestrator_wiring as w

    return IngestionIndexer(w.query_encoder, get_chunker(), w.vector_store)


@lru_cache
def get_query_encoder() -> QueryEncoder:
    # Built standalone: encoding must not depend on Chroma being reachable.
    from user.orchestrator.orchestrator_settings import settings

    provider = QueryEncoderProvider.create_provider(settings.embeddings_provider)
    return QueryEncoder(provider)
