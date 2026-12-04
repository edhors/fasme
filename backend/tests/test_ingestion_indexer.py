"""FR-15 / FR-16 / UC-8: indexing, chunk ids, duplicate handling, document update."""
import pytest

from modules.ingestion.ingestion_indexer import DocumentExistsError, IngestionIndexer
from modules.ingestion.ingestion_text_chunker import IngestionTextChunker
from modules.ingestion.document_loader import DocumentLoadError


def make_indexer(store, **chunker_kwargs):
    return IngestionIndexer(None, IngestionTextChunker(**chunker_kwargs), store)


def txt(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text)
    return p


@pytest.mark.req("FR-15", "Ingest-1A")
def test_ingest_stores_chunks_and_reports_count(store, tmp_path):
    ix = make_indexer(store, chunk_size=200, chunk_overlap=0)
    result = ix.ingest_file(txt(tmp_path, "a.txt", "sentence. " * 100), doc_id="a")
    assert result.doc_id == "a" and result.chunks > 1
    assert ix.count("a") == result.chunks == len(store._collection.rows)
    assert not result.skipped and not result.replaced


@pytest.mark.req("FR-16")
def test_chunk_ids_are_sequential_and_stable(store, tmp_path):
    ix = make_indexer(store, chunk_size=100, chunk_overlap=0)
    ix.ingest_file(txt(tmp_path, "a.txt", "word " * 200), doc_id="doc1")
    ids = [r["metadata"]["chunk_id"] for r in store._collection.rows]
    assert ids == [f"doc1_chunk_{i}" for i in range(len(ids))]


@pytest.mark.req("FR-16")
def test_every_chunk_links_to_document_id(store, tmp_path):
    ix = make_indexer(store, chunk_size=100, chunk_overlap=0)
    ix.ingest_file(txt(tmp_path, "a.txt", "word " * 200), doc_id="doc1")
    assert all(r["metadata"]["doc_id"] == "doc1" for r in store._collection.rows)


@pytest.mark.req("FR-16")
def test_two_documents_never_share_chunk_ids(store, tmp_path):
    ix = make_indexer(store, chunk_size=100, chunk_overlap=0)
    ix.ingest_file(txt(tmp_path, "a.txt", "alpha " * 100), doc_id="a")
    ix.ingest_file(txt(tmp_path, "b.txt", "beta " * 100), doc_id="b")
    ids = [r["metadata"]["chunk_id"] for r in store._collection.rows]
    assert len(ids) == len(set(ids))


@pytest.mark.req("FR-14")
def test_duplicate_doc_id_is_rejected_and_store_untouched(store, tmp_path):
    ix = make_indexer(store)
    ix.ingest_file(txt(tmp_path, "a.txt", "first"), doc_id="a")
    before = list(store._collection.rows)
    with pytest.raises(DocumentExistsError):
        ix.ingest_file(txt(tmp_path, "a2.txt", "second"), doc_id="a", on_exists="error")
    assert store._collection.rows == before


@pytest.mark.req("FR-14")
def test_skip_keeps_existing_document(store, tmp_path):
    ix = make_indexer(store)
    ix.ingest_file(txt(tmp_path, "a.txt", "original text"), doc_id="a")
    result = ix.ingest_file(txt(tmp_path, "a2.txt", "new text"), doc_id="a", on_exists="skip")
    assert result.skipped and result.chunks == 1
    assert store._collection.rows[0]["document"] == "original text"


@pytest.mark.req("FR-15", "HMW-5")
def test_replace_removes_old_version_completely(store, tmp_path):
    """Document update: after re-upload the old text must not remain searchable."""
    ix = make_indexer(store)
    ix.ingest_file(txt(tmp_path, "v1.txt", "Annual leave is 20 days"), doc_id="leave")
    result = ix.ingest_file(txt(tmp_path, "v2.txt", "Annual leave is 30 days"), doc_id="leave", on_exists="replace")
    assert result.replaced
    texts = [r["document"] for r in store._collection.rows]
    assert texts == ["Annual leave is 30 days"]


@pytest.mark.req("FR-15", "NFR-2")
def test_unreadable_replacement_does_not_destroy_existing_document(store, tmp_path):
    ix = make_indexer(store)
    ix.ingest_file(txt(tmp_path, "v1.txt", "good content"), doc_id="leave")
    bad = tmp_path / "v2.txt"
    bad.write_bytes(b"\xff\xfe\x00bad")
    with pytest.raises(DocumentLoadError):
        ix.ingest_file(bad, doc_id="leave", on_exists="replace")
    assert ix.count("leave") == 1


@pytest.mark.req("UC-8")
def test_delete_removes_only_that_document(store, tmp_path):
    ix = make_indexer(store)
    ix.ingest_file(txt(tmp_path, "a.txt", "aaa"), doc_id="a")
    ix.ingest_file(txt(tmp_path, "b.txt", "bbb"), doc_id="b")
    ix.delete("a")
    assert not ix.exists("a") and ix.exists("b")


@pytest.mark.req("FR-15")
def test_chunks_are_written_in_batches(store, tmp_path):
    ix = make_indexer(store, chunk_size=50, chunk_overlap=0)
    ix.ingest_file(txt(tmp_path, "a.txt", "word " * 200), doc_id="a", batch_size=4)
    assert max(store.add_calls) <= 4 and len(store.add_calls) > 1


@pytest.mark.req("FR-15")
def test_max_chunks_limits_indexing(store, tmp_path):
    ix = make_indexer(store, chunk_size=50, chunk_overlap=0)
    result = ix.ingest_file(txt(tmp_path, "a.txt", "word " * 200), doc_id="a", max_chunks=3)
    assert result.chunks == 3


@pytest.mark.req("FR-15")
@pytest.mark.parametrize(
    "kwargs",
    [{"on_exists": "overwrite"}, {"batch_size": 0}, {"max_chunks": 0}],
)
def test_invalid_arguments_are_rejected_before_anything_is_written(store, tmp_path, kwargs):
    ix = make_indexer(store)
    with pytest.raises(ValueError):
        ix.ingest_file(txt(tmp_path, "a.txt", "x"), doc_id="a", **kwargs)
    assert store._collection.rows == []
