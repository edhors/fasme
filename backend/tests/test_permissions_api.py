"""FR-19 / FR-20: permission-management endpoints (admin actions)."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.dependencies import get_spice_client
from modules.permissions.api import router
from tests.fakes import FakeSpice

H = {"X-User-Id": "admin1"}


@pytest.fixture
def env():
    spice = FakeSpice()
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_spice_client] = lambda: spice
    return TestClient(app, raise_server_exceptions=False), spice


@pytest.mark.req("FR-19", "Perm-1A")
def test_add_role_members_returns_204_and_writes_tuples(env):
    client, spice = env
    r = client.post("/permissions/role-members", headers=H,
                    json=[{"role_id": "hr", "user_id": "alice"}, {"role_id": "hr", "user_id": "bob"}])
    assert r.status_code == 204
    assert spice.written() == ["role:hr#member@user:alice", "role:hr#member@user:bob"]


@pytest.mark.req("FR-19")
def test_add_clearance_members_and_hierarchy(env):
    client, spice = env
    assert client.post("/permissions/clearance-members", headers=H,
                       json=[{"clearance_id": "secret", "user_id": "bob"}]).status_code == 204
    assert client.post("/permissions/clearance-hierarchy", headers=H,
                       json=[{"higher_clearance_id": "secret", "lower_clearance_id": "internal"}]).status_code == 204
    assert len(spice.written()) == 2


@pytest.mark.req("FR-19")
@pytest.mark.parametrize("url,body", [
    ("/permissions/role-members", [{"role_id": "hr"}]),
    ("/permissions/clearance-members", [{"user_id": "a"}]),
    ("/permissions/clearance-hierarchy", {"not": "a list"}),
])
def test_malformed_payloads_get_422(env, url, body):
    client, spice = env
    assert client.post(url, headers=H, json=body).status_code == 422
    assert spice.write_requests == []


@pytest.mark.req("FR-1")
@pytest.mark.parametrize("url", ["/permissions/role-members", "/permissions/clearance-members",
                                 "/permissions/clearance-hierarchy"])
def test_requires_a_user(env, url):
    client, _ = env
    assert client.post(url, json=[]).status_code == 401


@pytest.mark.req("FR-19")
def test_repeating_the_same_grant_is_accepted(env):
    client, _ = env
    body = [{"role_id": "hr", "user_id": "alice"}]
    assert client.post("/permissions/role-members", headers=H, json=body).status_code == 204
    assert client.post("/permissions/role-members", headers=H, json=body).status_code == 204


@pytest.mark.defect("DEF-2")
@pytest.mark.xfail(strict=True, reason="DEF-2: any authenticated user can grant roles (TODO(auth): admin only)")
@pytest.mark.req("FR-19", "Admin-2A", "Sec-2A")
def test_non_admin_cannot_grant_roles(env):
    client, _ = env
    r = client.post("/permissions/role-members", headers={"X-User-Id": "plain-employee"},
                    json=[{"role_id": "hr", "user_id": "plain-employee"}])
    assert r.status_code == 403


@pytest.mark.defect("DEF-8")
@pytest.mark.xfail(strict=True, reason="DEF-8: no revoke endpoint, so FR-19(2)/FR-20 revoke cannot be done through the API")
@pytest.mark.req("FR-19", "FR-20", "Perm-1B")
def test_a_revoke_endpoint_exists(env):
    client, _ = env
    r = client.request("DELETE", "/permissions/role-members", headers=H,
                       json=[{"role_id": "hr", "user_id": "alice"}])
    assert r.status_code not in (404, 405)
