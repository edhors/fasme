"""Is every feature actually reachable on the running app? (main.py)"""
import pytest
from fastapi.testclient import TestClient

from main import app

paths = set(app.openapi()["paths"])  # works across FastAPI versions
client = TestClient(app)


@pytest.mark.req("NFR-1")
def test_health_endpoint():
    assert client.get("/health").json() == {"status": "ok"}


@pytest.mark.req("FR-14")
def test_documents_router_is_registered():
    assert {"/documents", "/documents/{doc_id}"} <= paths


@pytest.mark.req("FR-4", "Chat-1A", "Chat-1B")
def test_chat_router_is_registered():
    assert "/chat" in paths


@pytest.mark.req("FR-19", "Perm-1A", "Perm-1B")
def test_permissions_router_is_registered():
    assert "/permissions/role-members" in paths


@pytest.mark.req("FR-1", "Auth-1A", "Auth-1B", "Auth-2A")
def test_login_and_logout_endpoints_exist():
    assert {"/auth/login", "/auth/logout"} <= paths


@pytest.mark.req("FR-17", "NFR-2")
@pytest.mark.defect("DEF-10")
@pytest.mark.xfail(strict=True, reason="DEF-10: no ingest status endpoint (upload is synchronous, no job record)")
def test_ingest_status_endpoint_exists():
    assert any("status" in p or "ingest" in p for p in paths)


@pytest.mark.req("FR-18", "Admin-1A", "Admin-1B")
def test_user_management_endpoints_exist():
    assert "/users" in paths


@pytest.mark.req("FR-2", "FR-3", "NFR-3", "Tenant-1A", "Sec-1A")
@pytest.mark.skip(reason="DEF-11 out of scope: one organisation per deployment")
def test_chunks_carry_a_tenant_id(tmp_path):
    from modules.ingestion.document_loader import DocumentLoader

    p = tmp_path / "a.txt"
    p.write_text("hello")
    assert "tenant_id" in DocumentLoader().load(p, doc_id="a")[0].metadata


@pytest.mark.req("Sec-2A")
def test_responses_carry_security_headers():
    headers = client.get("/health").headers
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["cross-origin-resource-policy"] == "same-origin"
