from functools import lru_cache

from modules.ingestion.ingestion_indexer import IngestionIndexer
from modules.ingestion.ingestion_text_chunker import IngestionTextChunker


@lru_cache
def get_chunker() -> IngestionTextChunker:
    return IngestionTextChunker()


@lru_cache
def get_indexer() -> IngestionIndexer:
    from core import clients as w

    return IngestionIndexer(w.query_encoder, get_chunker(), w.vector_store)


def get_query_encoder():
    from core import clients as w

    return w.query_encoder
