from functools import lru_cache

from modules.ingestion.document_loader import DocumentLoader
from modules.ingestion.ingestion_indexer import IngestionIndexer
from modules.ingestion.ingestion_text_chunker import IngestionTextChunker
from modules.ingestion.query_encoder import QueryEncoder
from modules.ingestion.query_encoder_provider import QueryEncoderProvider


@lru_cache
def get_document_loader() -> DocumentLoader:
    return DocumentLoader()


@lru_cache
def get_chunker() -> IngestionTextChunker:
    return IngestionTextChunker(loader=get_document_loader())


@lru_cache
def get_indexer() -> IngestionIndexer:
    from core import clients as w

    return IngestionIndexer(w.query_encoder, get_chunker(), w.vector_store)


@lru_cache
def get_query_encoder() -> QueryEncoder:
    # Built standalone: encoding must not depend on Chroma being reachable.
    from core.config import settings

    provider = QueryEncoderProvider.create_provider(settings.embeddings_provider)
    return QueryEncoder(provider)
