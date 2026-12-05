"""FR-8 / FR-9 / FR-16: building the context text (and citations) the LLM sees."""
import pytest

from modules.retrieval.chunk_fetcher import PolicyFilterChunkFetcher
from tests.fakes import FakeVectorStore


def store_with(*rows):
    s = FakeVectorStore()
    for chunk_id, text, meta in rows:
        s._collection.rows.append({"id": chunk_id, "document": text, "metadata": {"chunk_id": chunk_id, **meta}})
    return s


@pytest.mark.req("FR-5")
def test_no_chunks_gives_empty_string():
    assert PolicyFilterChunkFetcher(FakeVectorStore()).retrieve_chunks([]) == ""


@pytest.mark.req("FR-5", "FR-8")
def test_each_chunk_is_returned_with_source_and_content_in_order():
    s = store_with(("a_0", "Leave is 30 days", {"doc_id": "a"}), ("b_0", "Sick pay is full", {"doc_id": "b"}))
    out = PolicyFilterChunkFetcher(s).retrieve_chunks(["b_0", "a_0"])
    assert out.index("Sick pay") < out.index("Leave is 30")
    assert out.count("Source:") == 2 and out.count("Content:") == 2


@pytest.mark.req("FR-5")
def test_unknown_chunk_ids_are_skipped():
    s = store_with(("a_0", "text", {"doc_id": "a"}))
    out = PolicyFilterChunkFetcher(s).retrieve_chunks(["missing", "a_0"])
    assert "text" in out and out.count("Content:") == 1


@pytest.mark.req("FR-9", "NFR-7", "Cite-1A")
def test_source_exposes_document_id_and_page():
    s = store_with(("a_0", "text", {"doc_id": "leave-policy", "page": 3}))
    out = PolicyFilterChunkFetcher(s).retrieve_chunks(["a_0"])
    assert "leave-policy" in out and "(page 4)" in out  # stored 0-based, shown 1-based
