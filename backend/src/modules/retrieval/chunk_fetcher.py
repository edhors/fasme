from langchain_chroma import Chroma


class PolicyFilterChunkFetcher:
    def __init__(self, vector_store: Chroma):
        self.vector_store = vector_store

    def retrieve(self, chunks: list[str]) -> tuple[str, list[dict]]:
        """Return (context text for the LLM, one source record per chunk found)."""
        blocks, sources = [], []
        for chunk_id in chunks:
            results = self.vector_store._collection.get(where={"chunk_id": chunk_id})
            if not results or not results.get("documents"):
                continue

            metadata = (results.get("metadatas") or [None])[0] or {}
            doc_id = str(metadata.get("doc_id", ""))
            name = str(metadata.get("source_name") or doc_id or "unknown")
            page = metadata.get("page")
            page = page + 1 if isinstance(page, int) else None

            label = name if name == doc_id or not doc_id else f"{name} [{doc_id}]"
            if page is not None:
                label += f" (page {page})"
            blocks.append(f"Source: {label}\nContent: {results['documents'][0]}")
            sources.append(
                {
                    "doc_id": doc_id,
                    "source_name": name,
                    "page": page,
                    "chunk_id": chunk_id,
                    "excerpt": results["documents"][0],
                }
            )
        return "\n\n".join(blocks).strip(), sources

    def retrieve_chunks(self, chunks: list[str]) -> str:
        return self.retrieve(chunks)[0]
