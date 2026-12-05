"""FR-5 / FR-7: vector search thresholding and result shaping."""
import math

import pytest

from modules.retrieval.vector_search import VectorSearch
from tests.fakes import FakeVectorStore


def search_with(results, **kwargs):
    store = FakeVectorStore()
    store._collection.rows = [{"id": "x", "document": "d", "metadata": {}}]  # count() > 0
    store._collection.query_results = results
    args = {"allowed_doc_ids": ["a"], "k": 5, **kwargs}
    return VectorSearch(vector_store=store).search([0.1, 0.2], **args), store


def res(ids, distances, metas=None):
    out = {"ids": [ids], "distances": [distances]}
    if metas is not None:
        out["metadatas"] = [metas]
    return out


@pytest.mark.req("FR-5")
def test_returns_doc_id_chunk_id_and_score():
    out, _ = search_with(res(["u1"], [0.4], [{"doc_id": "a", "chunk_id": "a_0"}]))
    assert out == [{"doc_id": "a", "chunk_id": "a_0", "score": 0.4}]


@pytest.mark.req("FR-7", "Chat-2A")
def test_matches_beyond_the_threshold_are_dropped_so_no_evidence_is_possible():
    out, _ = search_with(res(["u1", "u2"], [0.4, 1.9], [{"doc_id": "a", "chunk_id": "a_0"}] * 2), threshold=1.5)
    assert [r["score"] for r in out] == [0.4]


@pytest.mark.req("FR-7")
def test_everything_over_threshold_returns_empty_list():
    out, _ = search_with(res(["u1"], [2.0], [{"doc_id": "a", "chunk_id": "a_0"}]), threshold=1.5)
    assert out == []


@pytest.mark.req("FR-5")
def test_distance_exactly_at_threshold_is_kept():
    out, _ = search_with(res(["u1"], [1.5], [{"doc_id": "a", "chunk_id": "a_0"}]), threshold=1.5)
    assert len(out) == 1


@pytest.mark.req("FR-5")
@pytest.mark.parametrize("bad", [math.nan, math.inf])
def test_nan_and_infinite_distances_are_ignored(bad):
    out, _ = search_with(res(["u1"], [bad], [{"doc_id": "a", "chunk_id": "a_0"}]))
    assert out == []


@pytest.mark.req("FR-5")
def test_missing_metadata_falls_back_to_vector_id():
    out, _ = search_with(res(["uuid-9"], [0.3], [{}]))
    assert out[0]["doc_id"] == "uuid-9" and out[0]["chunk_id"] == "uuid-9"


@pytest.mark.req("FR-5")
def test_empty_collection_or_empty_embedding_returns_empty():
    assert VectorSearch(vector_store=FakeVectorStore()).search([0.1], ["a"], k=5) == []
    out, _ = search_with(res(["u"], [0.1]))
    assert VectorSearch(vector_store=FakeVectorStore()).search([], ["a"], k=5) == []


@pytest.mark.req("FR-5")
def test_no_hits_returns_empty():
    out, _ = search_with({"ids": [[]], "distances": [[]]})
    assert out == []


@pytest.mark.req("NFR-1", "FR-12")
def test_search_is_limited_to_k_and_to_the_allowed_documents():
    _, store = search_with(res(["u"], [0.1], [{"doc_id": "a", "chunk_id": "a_0"}]), k=3)
    assert store._collection.last_query_kwargs["n_results"] == 3
    assert store._collection.last_query_kwargs["where"] == {"doc_id": {"$in": ["a"]}}


@pytest.mark.req("FR-12", "Sec-2A")
def test_no_allowed_documents_means_the_index_is_never_queried():
    out, store = search_with(res(["u"], [0.1], [{"doc_id": "a", "chunk_id": "a_0"}]), allowed_doc_ids=[])
    assert out == [] and store._collection.last_query_kwargs is None
