from typing import List

from langchain_core.documents import Document
from .ingestion_text_chunker import IngestionTextChunker
from .query_encoder import QueryEncoder
from langchain_core.vectorstores import VectorStore


class IngestionIndexer:
    def __init__(
        self,
        query_encoder: QueryEncoder,
        text_chunker: IngestionTextChunker,
        vector_store: VectorStore,
    ):
        self._query_encoder = query_encoder
        self._text_chunker = text_chunker
        self._vector_store = vector_store

    def index(self, documents: List[Document]) -> None:
        split_documents = self._text_chunker.split_documents(documents)
        chunk_counter = {}
        for chunk in split_documents:
            chunk.metadata = {} if chunk.metadata is None else dict(chunk.metadata)
            doc_id = chunk.metadata.get("doc_id") or chunk.metadata.get(
                "document_id", "default"
            )
            if doc_id not in chunk_counter:
                chunk_counter[doc_id] = 0
            chunk.metadata["chunk_id"] = (
                f"{doc_id}_chunk_{chunk_counter[doc_id]}"
            )
            chunk_counter[doc_id] += 1
        self._vector_store.add_documents(split_documents)
