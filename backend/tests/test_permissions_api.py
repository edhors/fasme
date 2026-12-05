"""FR-19 / FR-20: permission-management endpoints (admin actions)."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.dependencies import get_spice_client
from modules.permissions.api import router
from tests.fakes import FakeSpice
from tests.helpers import auth_headers

H = auth_headers("admin1")


@pytest.fixture
def env():
    spice = FakeSpice(admins={"admin1"})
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


@pytest.mark.req("FR-19", "Admin-2A", "Sec-2A")
def test_non_admin_cannot_grant_roles(env):
    client, spice = env
    r = client.post("/permissions/role-members", headers=auth_headers("plain-employee"),
                    json=[{"role_id": "hr", "user_id": "plain-employee"}])
    assert r.status_code == 403
    assert spice.write_requests == []


@pytest.mark.req("FR-19", "FR-20", "Perm-1B")
def test_a_revoke_endpoint_exists(env):
    client, spice = env
    r = client.request("DELETE", "/permissions/role-members", headers=H,
                       json=[{"role_id": "hr", "user_id": "alice"}])
    assert r.status_code == 204
    update = spice.write_requests[0].updates[0]
    assert update.operation == update.Operation.OPERATION_DELETE  # the tuple is removed, not touched


@pytest.mark.req("FR-19", "FR-20", "Perm-1B")
@pytest.mark.parametrize("url,body,tuple_", [
    ("/permissions/role-members", [{"role_id": "hr", "user_id": "alice"}], "role:hr#member@user:alice"),
    ("/permissions/clearance-members", [{"clearance_id": "secret", "user_id": "bob"}], "clearance:secret#member@user:bob"),
    ("/permissions/clearance-hierarchy", [{"higher_clearance_id": "secret", "lower_clearance_id": "internal"}],
     "clearance:internal#higher_clearance@clearance:secret"),
])
def test_every_grant_can_be_revoked(env, url, body, tuple_):
    client, spice = env
    assert client.request("DELETE", url, headers=H, json=body).status_code == 204
    assert spice.written() == [tuple_]


@pytest.mark.req("FR-19", "Sec-2A")
@pytest.mark.parametrize("method", ["POST", "DELETE"])
@pytest.mark.parametrize("url", ["/permissions/role-members", "/permissions/clearance-members",
                                 "/permissions/clearance-hierarchy"])
def test_every_permission_route_is_admin_only(env, method, url):
    client, spice = env
    r = client.request(method, url, headers=auth_headers("plain-employee"), json=[])
    assert r.status_code == 403 and spice.write_requests == []


@pytest.mark.req("FR-19", "Sec-2A")
@pytest.mark.parametrize("value", ["", "   "])
def test_blank_ids_are_rejected(env, value):
    client, spice = env
    r = client.post("/permissions/role-members", headers=H, json=[{"role_id": value, "user_id": "a"}])
    assert r.status_code == 422 and spice.write_requests == []


def test_user_memberships_reflect_grants_and_revokes(env):
    client, _ = env
    client.post("/permissions/role-members", headers=H,
                json=[{"role_id": "hr", "user_id": "a/b"}, {"role_id": "legal", "user_id": "a/b"},
                      {"role_id": "finance", "user_id": "other"}])
    client.post("/permissions/clearance-members", headers=H,
                json=[{"clearance_id": "secret", "user_id": "a/b"}])
    client.request("DELETE", "/permissions/role-members", headers=H,
                   json=[{"role_id": "legal", "user_id": "a/b"}])
    r = client.get("/permissions/users/a/b", headers=H)
    assert r.status_code == 200 and r.json() == {"roles": ["hr"], "clearances": ["secret"]}


@pytest.mark.req("FR-1")
def test_user_memberships_are_admin_only(env):
    client, _ = env
    assert client.get("/permissions/users/alice").status_code == 401
    assert client.get("/permissions/users/alice", headers=auth_headers("plain")).status_code == 403
