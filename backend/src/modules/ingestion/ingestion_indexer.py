from dataclasses import dataclass
from pathlib import Path
from typing import List, Literal, Optional, Union

from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore

from .ingestion_text_chunker import IngestionTextChunker
from .query_encoder import QueryEncoder

OnExists = Literal["error", "skip", "replace"]


class DocumentExistsError(ValueError):
    """A document with this doc_id is already indexed."""


@dataclass(frozen=True)
class IngestionResult:
    doc_id: str
    pages: int  # source pages/sections extracted by the loader (0 if skipped)
    chunks: int  # chunks stored for this doc_id after the call
    skipped: bool = False  # on_exists="skip" and the document was already indexed
    replaced: bool = False  # on_exists="replace" and old chunks were removed first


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

    # -- document lifecycle -------------------------------------------------

    def exists(self, doc_id: str) -> bool:
        found = self._vector_store.get(where={"doc_id": doc_id}, limit=1)
        return bool(found["ids"])

    def count(self, doc_id: str) -> int:
        return len(self._vector_store.get(where={"doc_id": doc_id})["ids"])

    def delete(self, doc_id: str) -> None:
        self._vector_store.delete(where={"doc_id": doc_id})

    # -- ingestion ----------------------------------------------------------

    def ingest_file(
        self,
        file_path: Union[str, Path],
        doc_id: Optional[str] = None,
        *,
        on_exists: OnExists = "error",
        batch_size: int = 100,
        max_chunks: Optional[int] = None,
        source_name: Optional[str] = None,
    ) -> IngestionResult:
        """Load, chunk, embed and store one file in the vector store.

        doc_id defaults to the file name without its suffix.
        on_exists: "error" raises DocumentExistsError, "skip" leaves the stored
            document untouched, "replace" deletes its chunks before re-indexing.
        batch_size: chunks embedded and written per call to the vector store.
        max_chunks: only index the first N chunks (sampling / dry runs).
        source_name: file name shown in citations; defaults to the name on disk.

        Raises UnsupportedFileTypeError / DocumentLoadError (from the loader)
        before anything is written, and DocumentExistsError per on_exists.
        """
        if on_exists not in ("error", "skip", "replace"):
            raise ValueError(f"Invalid on_exists: {on_exists!r}")
        if batch_size < 1:
            raise ValueError("batch_size must be >= 1")
        if max_chunks is not None and max_chunks < 1:
            raise ValueError("max_chunks must be >= 1")

        # Load first: an unreadable file must not touch existing data.
        documents = self._text_chunker.load_file(
            file_path, doc_id=doc_id, source_name=source_name
        )
        resolved_id = documents[0].metadata["doc_id"]

        replaced = False
        if self.exists(resolved_id):
            if on_exists == "error":
                raise DocumentExistsError(f"Document '{resolved_id}' already exists")
            if on_exists == "skip":
                return IngestionResult(
                    resolved_id, pages=0, chunks=self.count(resolved_id), skipped=True
                )
            self.delete(resolved_id)
            replaced = True

        self.index(documents, batch_size=batch_size, max_chunks=max_chunks)
        return IngestionResult(
            resolved_id,
            pages=len(documents),
            chunks=self.count(resolved_id),
            replaced=replaced,
        )

    def index(
        self,
        documents: List[Document],
        *,
        batch_size: int = 100,
        max_chunks: Optional[int] = None,
    ) -> None:
        chunks = self._text_chunker.split_documents(documents)
        if max_chunks is not None:
            chunks = chunks[:max_chunks]

        chunk_counter = {}
        for chunk in chunks:
            chunk.metadata = {} if chunk.metadata is None else dict(chunk.metadata)
            doc_id = chunk.metadata.get("doc_id") or chunk.metadata.get(
                "document_id", "default"
            )
            n = chunk_counter.get(doc_id, 0)
            chunk.metadata["chunk_id"] = f"{doc_id}_chunk_{n}"
            chunk_counter[doc_id] = n + 1

        for start in range(0, len(chunks), batch_size):
            self._vector_store.add_documents(chunks[start : start + batch_size])
