"""FR-15 / FR-16: chunking keeps size limits and per-chunk document metadata."""
import pytest
from langchain_core.documents import Document

from modules.ingestion.ingestion_text_chunker import IngestionTextChunker


@pytest.mark.req("FR-15")
def test_chunks_respect_chunk_size():
    text = " ".join(f"word{i}" for i in range(2000))
    chunks = IngestionTextChunker(chunk_size=200, chunk_overlap=20).split_text(text)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)


@pytest.mark.req("FR-15")
def test_short_text_is_a_single_chunk():
    assert IngestionTextChunker().split_text("short policy") == ["short policy"]


@pytest.mark.req("FR-16")
def test_every_chunk_keeps_doc_id_and_start_index():
    doc = Document(page_content="para one. " * 300, metadata={"doc_id": "hr-1", "page": 2})
    chunks = IngestionTextChunker(chunk_size=300, chunk_overlap=30).split_documents([doc])
    assert len(chunks) > 1
    assert all(c.metadata["doc_id"] == "hr-1" for c in chunks)
    assert all(c.metadata["page"] == 2 for c in chunks)  # page locator survives (FR-9)
    assert all("start_index" in c.metadata for c in chunks)


@pytest.mark.req("FR-15")
def test_overlap_repeats_text_between_neighbouring_chunks():
    text = " ".join(f"w{i}" for i in range(400))
    chunks = IngestionTextChunker(chunk_size=100, chunk_overlap=40).split_text(text)
    assert set(chunks[0].split()[-3:]) & set(chunks[1].split())


@pytest.mark.req("FR-16")
def test_assign_doc_id_strips_and_overwrites():
    docs = [Document(page_content="x", metadata={"doc_id": "old"})]
    IngestionTextChunker.assign_doc_id(docs, "  new  ")
    assert docs[0].metadata["doc_id"] == "new"


@pytest.mark.req("FR-15")
def test_load_and_split_reads_file(tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("hello " * 500)
    chunks = IngestionTextChunker(chunk_size=300, chunk_overlap=0).load_and_split(p, doc_id="a")
    assert len(chunks) > 1 and chunks[0].metadata["doc_id"] == "a"
