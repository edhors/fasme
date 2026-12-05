"""Upload / list / delete endpoints (FR-14, FR-15, FR-17, UC-5, UC-8, Ingest-1A/1B, Sec-4A)."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.config import settings
from core.dependencies import get_spice_client, get_vector_store
from modules.documents.api import router
from modules.ingestion.dependencies import get_chunker, get_indexer
from modules.ingestion.ingestion_indexer import IngestionIndexer
from modules.ingestion.ingestion_text_chunker import IngestionTextChunker
from tests.fakes import FakeSpice, FakeVectorStore
from tests.helpers import auth_headers, make_docx, make_pdf

USER = auth_headers("admin1")
EMPLOYEE = auth_headers("plain-employee")
FORM = {"doc_id": "leave", "viewer_dept_role_id": "hr",
        "viewer_project_role_id": "p1", "required_clearance_id": "internal"}


@pytest.fixture
def env():
    store, spice = FakeVectorStore(), FakeSpice(admins={"admin1"})
    chunker = IngestionTextChunker(chunk_size=200, chunk_overlap=0)
    indexer = IngestionIndexer(None, chunker, store)
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_vector_store] = lambda: store
    app.dependency_overrides[get_spice_client] = lambda: spice
    app.dependency_overrides[get_chunker] = lambda: chunker
    app.dependency_overrides[get_indexer] = lambda: indexer
    client = TestClient(app, raise_server_exceptions=False)
    return client, store, spice


def upload(client, name="leave.txt", data=b"Annual leave is 30 days. " * 40, form=None, headers=USER):
    return client.post("/documents", headers=headers, data=form or FORM, files={"file": (name, data)})


# ---- happy paths --------------------------------------------------------------
@pytest.mark.req("FR-14", "FR-15", "Ingest-1A")
def test_upload_txt_returns_201_with_chunk_count(env):
    client, store, _ = env
    r = upload(client)
    assert r.status_code == 201
    assert r.json()["doc_id"] == "leave" and r.json()["chunks"] == len(store._collection.rows) > 1


@pytest.mark.req("FR-14", "FR-15", "Ingest-1A")
def test_upload_pdf_is_indexed_and_searchable_text_is_stored(env):
    client, store, _ = env
    r = upload(client, "policy.pdf", make_pdf("Overtime rate is one and a half times"), {**FORM, "doc_id": "ot"})
    assert r.status_code == 201
    assert "Overtime rate" in store._collection.rows[0]["document"]


@pytest.mark.req("FR-14", "FR-15")
def test_upload_docx_is_indexed(env):
    client, store, _ = env
    assert upload(client, "p.docx", make_docx("Ramadan working hours"), {**FORM, "doc_id": "r"}).status_code == 201


@pytest.mark.req("FR-19", "FR-12", "Ingest-1A")
def test_upload_writes_access_rules_to_spicedb(env):
    client, _, spice = env
    upload(client)
    assert spice.written() == [
        "document:leave#viewer_dept@role:hr",
        "document:leave#viewer_project@role:p1",
        "document:leave#required_clearance@clearance:internal",
    ]


@pytest.mark.req("FR-16")
def test_doc_id_is_trimmed(env):
    client, store, _ = env
    assert upload(client, form={**FORM, "doc_id": "  leave  "}).json()["doc_id"] == "leave"


# ---- rejection paths ----------------------------------------------------------
@pytest.mark.req("FR-14", "Ingest-1B")
@pytest.mark.parametrize("name", ["virus.exe", "movie.mp4", "noext", "a.zip"])
def test_unsupported_file_type_gets_415_and_nothing_is_stored(env, name):
    client, store, spice = env
    r = upload(client, name)
    assert r.status_code == 415 and "Allowed" in r.json()["detail"]
    assert store._collection.rows == [] and spice.write_requests == []


@pytest.mark.req("FR-14")
def test_duplicate_doc_id_gets_409_and_no_second_write(env):
    client, store, spice = env
    upload(client)
    rows, writes = len(store._collection.rows), len(spice.write_requests)
    r = upload(client, data=b"different text")
    assert r.status_code == 409
    assert len(store._collection.rows) == rows and len(spice.write_requests) == writes


@pytest.mark.req("FR-14", "Sec-4A")
def test_oversized_file_gets_413(env, monkeypatch):
    client, store, _ = env
    monkeypatch.setattr(settings, "max_upload_mb", 1)
    r = upload(client, data=b"a" * (1024 * 1024 + 1))
    assert r.status_code == 413 and store._collection.rows == []


@pytest.mark.req("FR-14", "Sec-4A")
def test_file_exactly_at_the_limit_is_accepted(env, monkeypatch):
    client, _, _ = env
    monkeypatch.setattr(settings, "max_upload_mb", 1)
    assert upload(client, data=b"a" * (1024 * 1024)).status_code == 201


@pytest.mark.req("FR-15", "NFR-2")
@pytest.mark.parametrize("name,data", [("e.txt", b""), ("b.txt", b"\xff\xfe\x00"),
                                       ("c.pdf", b"not a pdf"), ("c.docx", b"not a zip")])
def test_unreadable_files_get_400_and_nothing_is_stored(env, name, data):
    client, store, spice = env
    assert upload(client, name, data).status_code == 400
    assert store._collection.rows == [] and spice.write_requests == []


@pytest.mark.req("FR-14")
def test_missing_form_field_gets_422(env):
    client, _, _ = env
    form = {k: v for k, v in FORM.items() if k != "required_clearance_id"}
    assert upload(client, form=form).status_code == 422


@pytest.mark.req("Sec-4A")
def test_client_filename_cannot_escape_the_temp_directory(env, tmp_path):
    client, _, _ = env
    assert upload(client, "../../../evil.txt", b"hello there").status_code == 201
    assert not (tmp_path.parent / "evil.txt").exists()


@pytest.mark.req("FR-15", "FR-12")
def test_failed_permission_write_rolls_back_indexed_chunks(env):
    client, store, spice = env
    spice.fail_writes = True
    assert upload(client).status_code == 500
    assert store._collection.rows == []  # no searchable document without permissions


# ---- list / delete ------------------------------------------------------------
@pytest.mark.req("UC-5")
def test_list_returns_documents_with_chunk_counts_sorted(env):
    client, _, spice = env
    upload(client, form={**FORM, "doc_id": "b"})
    upload(client, form={**FORM, "doc_id": "a"})
    spice.allowed = {"a", "b"}
    body = client.get("/documents", headers=USER).json()
    assert [d["doc_id"] for d in body] == ["a", "b"] and all(d["chunks"] > 0 for d in body)
    assert [d["source_name"] for d in body] == ["leave.txt", "leave.txt"]  # original file name


@pytest.mark.req("UC-8", "FR-12")
def test_delete_removes_chunks_and_spicedb_tuples(env):
    client, store, spice = env
    upload(client)
    r = client.delete("/documents/leave", headers=USER)
    assert r.status_code == 204 and store._collection.rows == []
    f = spice.delete_requests[0].relationship_filter
    assert (f.resource_type, f.optional_resource_id) == ("document", "leave")


@pytest.mark.req("UC-8")
def test_delete_unknown_document_gets_404_and_second_delete_too(env):
    client, _, spice = env
    assert client.delete("/documents/nope", headers=USER).status_code == 404
    upload(client)
    client.delete("/documents/leave", headers=USER)
    assert client.delete("/documents/leave", headers=USER).status_code == 404
    assert len(spice.delete_requests) == 1


@pytest.mark.req("UC-8")
def test_delete_only_affects_the_named_document(env):
    client, store, _ = env
    upload(client, form={**FORM, "doc_id": "a"})
    upload(client, form={**FORM, "doc_id": "b"})
    client.delete("/documents/a", headers=USER)
    assert {r["metadata"]["doc_id"] for r in store._collection.rows} == {"b"}


@pytest.mark.req("FR-1")
@pytest.mark.parametrize("method,url", [("get", "/documents"), ("delete", "/documents/x")])
def test_endpoints_require_a_user(env, method, url):
    client, _, _ = env
    assert getattr(client, method)(url).status_code == 401
    assert upload(client, headers={}).status_code == 401


# ---- DEF-6 / DEF-2 / DEF-3 (fixed), DEF-5 (fixed)
@pytest.mark.req("FR-19", "FR-12")
@pytest.mark.parametrize("field", ["viewer_dept_role_id", "viewer_project_role_id", "required_clearance_id"])
def test_blank_access_ids_are_rejected(env, field):
    client, store, spice = env
    r = upload(client, form={**FORM, field: "   "})
    assert r.status_code in (400, 422)


@pytest.mark.req("FR-14", "FR-16")
def test_blank_doc_id_is_rejected(env):
    client, _, _ = env
    assert upload(client, form={**FORM, "doc_id": "   "}).status_code in (400, 422)


@pytest.mark.req("FR-14", "FR-18", "Admin-2A", "Sec-2A")
def test_non_admin_cannot_upload(env):
    client, store, spice = env
    assert upload(client, headers=EMPLOYEE).status_code == 403
    assert store._collection.rows == [] and spice.write_requests == []


@pytest.mark.req("UC-8", "Admin-2A", "Sec-2A")
def test_non_admin_cannot_delete(env):
    client, _, _ = env
    upload(client)
    assert client.delete("/documents/leave", headers=EMPLOYEE).status_code == 403
    assert client.get("/documents", headers=USER).status_code == 200


@pytest.mark.req("FR-12", "Sec-2A")
def test_listing_hides_documents_the_user_cannot_view(env):
    client, _, spice = env
    upload(client)
    spice.allowed = set()  # this user may view nothing
    assert client.get("/documents", headers=auth_headers("bob")).json() == []


@pytest.mark.req("FR-9", "FR-16", "NFR-7", "Cite-1A")
def test_citation_shows_original_filename_not_server_path(env):
    from modules.retrieval.chunk_fetcher import PolicyFilterChunkFetcher

    client, store, _ = env
    upload(client, "Leave Policy 2025.txt", b"Annual leave is 30 days.")
    chunk_id = store._collection.rows[0]["metadata"]["chunk_id"]
    out = PolicyFilterChunkFetcher(store).retrieve_chunks([chunk_id])
    assert "Leave Policy 2025" in out and "upload.txt" not in out and "/tmp" not in out


@pytest.mark.req("FR-19", "Sec-2A")
@pytest.mark.parametrize("doc_id", ["has space", "a.b", "*", "x#view@user:eve"])
def test_ids_spicedb_cannot_store_are_rejected_before_indexing(env, doc_id):
    client, store, spice = env
    assert upload(client, form={**FORM, "doc_id": doc_id}).status_code == 422
    assert store._collection.rows == [] and spice.write_requests == []


@pytest.mark.req("FR-14", "Sec-2A")
@pytest.mark.parametrize("sent,shown", [("../../etc/passwd.txt", "passwd.txt"),
                                        ("..\\..\\boot.txt", "boot.txt")])
def test_path_like_file_names_are_reduced_to_the_base_name(env, sent, shown):
    client, store, _ = env
    assert upload(client, sent, b"hello").status_code == 201
    assert store._collection.rows[0]["metadata"]["source_name"] == shown


@pytest.mark.req("FR-14", "Ingest-1B")
@pytest.mark.parametrize("name", ["broken.pdf", "broken.docx", "binary.txt"])
def test_malformed_files_are_rejected_and_leave_nothing_behind(env, name):
    client, store, spice = env
    assert upload(client, name, bytes(range(256)) * 4).status_code == 400
    assert store._collection.rows == [] and spice.write_requests == []
