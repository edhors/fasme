import math
from typing import Any, Dict, List, Optional

from langchain_chroma import Chroma


class VectorSearch:
    def __init__(self, _query_encoder=None, vector_store: Optional[Chroma] = None):
        self._vector_store = vector_store

    def search(
        self,
        query_embeddings: List[float],
        allowed_doc_ids: List[str],
        k: int,
        threshold: float = 1.5,
    ) -> List[Dict[str, Any]]:
        """The k nearest chunks within `threshold`, searching only the allowed documents."""
        # No allowed documents means no query: an unfiltered search would see everything.
        if not query_embeddings or not allowed_doc_ids:
            return []

        collection = self._vector_store._collection

        if collection.count() == 0:
            return []

        results = collection.query(
            query_embeddings=[query_embeddings],
            n_results=k,
            where={"doc_id": {"$in": list(allowed_doc_ids)}},
        )

        if not results.get("ids") or not results["ids"][0]:
            return []

        ids = results["ids"][0]
        distances = results["distances"][0]
        metadatas = results.get("metadatas", [[]])[0] if results.get("metadatas") else []

        processed_results = []

        for i, (doc_id, distance) in enumerate(zip(ids, distances)):
            distance = float(distance)

            if math.isnan(distance) or math.isinf(distance):
                continue

            if distance > threshold:
                continue

            metadata = (
                metadatas[i] if i < len(metadatas) and isinstance(metadatas[i], dict) else {}
            )

            doc_id_meta = metadata.get("doc_id") if metadata else None
            chunk_id = metadata.get("chunk_id") if metadata else None

            if doc_id_meta is None:
                doc_id_meta = str(doc_id) if doc_id is not None else f"unknown_{i}"
            if chunk_id is None:
                chunk_id = str(doc_id) if doc_id is not None else f"unknown_{i}"

            processed_results.append(
                {
                    "doc_id": str(doc_id_meta),
                    "chunk_id": str(chunk_id),
                    "score": distance,
                }
            )

        return processed_results
