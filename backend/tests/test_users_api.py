"""FR-18: admin user management."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.dependencies import get_spice_client
from modules.auth.api import router as auth_router
from modules.auth.dependencies import get_user_store
from modules.auth.user_store import UserStore
from modules.auth.users_api import router
from tests.fakes import FakeSpice
from tests.helpers import auth_headers

PASSWORD = "a-long-password"
NEW = {"user_id": "carol", "password": PASSWORD}


@pytest.fixture
def env():
    store = UserStore()
    store.create_user("admin1", PASSWORD)
    store.create_user("bob", PASSWORD)
    app = FastAPI()
    app.include_router(router)
    app.include_router(auth_router)
    app.dependency_overrides[get_spice_client] = lambda: FakeSpice(admins={"admin1"})
    app.dependency_overrides[get_user_store] = lambda: store
    client = TestClient(app)

    def login(user_id):
        r = client.post("/auth/login", json={"user_id": user_id, "password": PASSWORD})
        return {"Authorization": f"Bearer {r.json()['access_token']}"} if r.is_success else None

    return client, login


@pytest.mark.req("FR-18", "Admin-1A")
def test_admin_creates_a_user_who_can_then_log_in(env):
    client, login = env
    r = client.post("/users", headers=login("admin1"), json=NEW)
    assert r.status_code == 201 and r.json() == {"user_id": "carol", "is_active": True}
    assert login("carol")


@pytest.mark.req("FR-18", "Admin-1A")
def test_list_never_exposes_password_hashes(env):
    client, login = env
    r = client.get("/users", headers=login("admin1"))
    assert r.json() == [{"user_id": u, "is_active": True} for u in ("admin1", "bob")]


@pytest.mark.req("FR-18", "Admin-1B")
def test_deactivation_cuts_off_existing_tokens_and_login(env):
    client, login = env
    admin, bob = login("admin1"), login("bob")
    assert client.patch("/users/bob", headers=admin, json={"is_active": False}).status_code == 200
    assert client.post("/auth/logout", headers=bob).status_code == 401
    assert login("bob") is None
    client.patch("/users/bob", headers=admin, json={"is_active": True})
    assert login("bob")


@pytest.mark.req("FR-18", "Sec-2A")
@pytest.mark.parametrize("method,url,body", [
    ("post", "/users", NEW),
    ("get", "/users", None),
    ("patch", "/users/admin1", {"is_active": False}),
])
def test_only_admins_can_manage_users(env, method, url, body):
    client, login = env
    kwargs = {} if body is None else {"json": body}
    assert client.request(method, url, headers=login("bob"), **kwargs).status_code == 403
    assert client.request(method, url, **kwargs).status_code == 401
    assert login("carol") is None and login("admin1")


@pytest.mark.req("FR-18")
@pytest.mark.parametrize("body,status", [
    ({"user_id": "bob", "password": PASSWORD}, 409),
    ({"user_id": "has space", "password": PASSWORD}, 422),
    ({"user_id": "carol", "password": "short"}, 422),
    ({"user_id": "carol", "password": "x" * 73}, 422),
])
def test_invalid_creation_is_rejected_without_echoing_the_password(env, body, status):
    client, login = env
    r = client.post("/users", headers=login("admin1"), json=body)
    assert r.status_code == status and body["password"] not in r.text


@pytest.mark.req("FR-18")
def test_unknown_user_and_self_deactivation_are_refused(env):
    client, login = env
    admin = login("admin1")
    assert client.patch("/users/nobody", headers=admin, json={"is_active": False}).status_code == 404
    assert client.patch("/users/admin1", headers=admin, json={"is_active": False}).status_code == 409
    assert login("admin1")
