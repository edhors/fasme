"""FR-1: authentication with signed, expiring, revocable bearer tokens."""
import time

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from core.config import settings
from core.dependencies import get_spice_client
from modules.auth.api import router as auth_router
from modules.auth.dependencies import get_current_user_id, get_user_store
from modules.auth.security import create_access_token, hash_password, verify_password
from modules.auth.user_store import UserExistsError, UserStore
from tests.fakes import FakeSpice
from tests.helpers import auth_headers

app = FastAPI()
app.include_router(auth_router)


@app.get("/whoami")
def whoami(uid: str = Depends(get_current_user_id)):
    return {"user": uid}


client = TestClient(app)
PASSWORD = "correct-horse-battery"


def _token(claims: dict, secret=None, algorithm="HS256") -> dict:
    secret = secret or settings.jwt_secret.get_secret_value()
    return {"Authorization": "Bearer " + jwt.encode(claims, secret, algorithm=algorithm)}


def _claims(**over):
    base = {"sub": "alice", "jti": "j-" + str(time.time_ns()), "exp": int(time.time()) + 600}
    return {**base, **over}


@pytest.fixture(autouse=True)
def _alice():
    auth_headers("alice")  # makes sure the user exists in the store


@pytest.mark.req("FR-1", "Auth-1B")
def test_request_without_a_token_is_rejected():
    r = client.get("/whoami")
    assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer"


@pytest.mark.req("FR-1", "Auth-1A")
def test_request_with_a_valid_token_is_accepted():
    r = client.get("/whoami", headers=auth_headers("alice"))
    assert r.status_code == 200 and r.json() == {"user": "alice"}


@pytest.mark.req("FR-1", "Sec-2A")
def test_a_forged_user_id_without_a_token_is_rejected():
    r = client.get("/whoami", headers={"X-User-Id": "someone-elses-id"})
    assert r.status_code == 401


@pytest.mark.req("FR-1", "Sec-2A")
def test_token_signed_with_another_secret_is_rejected():
    assert client.get("/whoami", headers=_token(_claims(), secret="x" * 40)).status_code == 401


@pytest.mark.req("FR-1", "Sec-2A")
def test_unsigned_alg_none_token_is_rejected():
    forged = jwt.encode(_claims(), key=None, algorithm="none")
    assert client.get("/whoami", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


@pytest.mark.req("FR-1", "Sec-2A")
def test_expired_token_is_rejected():
    assert client.get("/whoami", headers=_token(_claims(exp=int(time.time()) - 5))).status_code == 401


@pytest.mark.req("FR-1")
@pytest.mark.parametrize("missing", ["sub", "jti", "exp"])
def test_token_missing_a_required_claim_is_rejected(missing):
    claims = _claims()
    del claims[missing]
    assert client.get("/whoami", headers=_token(claims)).status_code == 401


@pytest.mark.req("FR-1", "Sec-2A")
def test_token_for_an_unknown_user_is_rejected():
    assert client.get("/whoami", headers=_token(_claims(sub="ghost"))).status_code == 401


@pytest.mark.req("FR-1")
def test_garbage_and_wrong_scheme_are_rejected():
    assert client.get("/whoami", headers={"Authorization": "Bearer not.a.jwt"}).status_code == 401
    assert client.get("/whoami", headers={"Authorization": "Basic abc"}).status_code == 401


@pytest.mark.req("FR-1", "Auth-1A")
def test_login_returns_a_working_token():
    auth_headers("bob-login")
    store = get_user_store()
    store.create_user("carol", PASSWORD)
    r = client.post("/auth/login", json={"user_id": "carol", "password": PASSWORD})
    body = r.json()
    assert r.status_code == 200 and body["token_type"] == "bearer" and body["expires_in"] > 0
    me = client.get("/whoami", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.json() == {"user": "carol"}


@pytest.mark.req("FR-1", "Auth-1B")
@pytest.mark.parametrize("user_id,password", [("alice", "wrong-password-1"), ("nobody", PASSWORD)])
def test_bad_credentials_get_the_same_generic_401(user_id, password):
    r = client.post("/auth/login", json={"user_id": user_id, "password": password})
    assert r.status_code == 401 and r.json() == {"detail": "Invalid credentials"}


@pytest.mark.req("FR-1", "Sec-2A")
def test_deactivated_user_cannot_log_in_or_use_an_existing_token():
    store = get_user_store()
    store.create_user("dave", PASSWORD)
    headers = auth_headers("dave")
    assert client.get("/whoami", headers=headers).status_code == 200
    store.set_active("dave", False)
    assert client.get("/whoami", headers=headers).status_code == 401
    assert client.post("/auth/login", json={"user_id": "dave", "password": PASSWORD}).status_code == 401


@pytest.mark.req("FR-1", "Auth-2A")
def test_logout_revokes_the_token():
    headers = auth_headers("alice")
    assert client.get("/whoami", headers=headers).status_code == 200
    assert client.post("/auth/logout", headers=headers).status_code == 204
    assert client.get("/whoami", headers=headers).status_code == 401
    assert client.get("/whoami", headers=auth_headers("alice")).status_code == 200  # new token still fine


@pytest.mark.req("FR-1", "Auth-2A")
def test_logout_needs_a_token():
    assert client.post("/auth/logout").status_code == 401


# ---- units ------------------------------------------------------------------
def test_password_hashing_roundtrip_and_limits():
    h = hash_password(PASSWORD)
    assert h != PASSWORD and verify_password(PASSWORD, h)
    assert not verify_password("wrong-password-1", h)
    assert not verify_password("x", None)  # unknown user
    with pytest.raises(ValueError):
        hash_password("short")
    with pytest.raises(ValueError):
        hash_password("a" * 73)
    assert not verify_password("a" * 200, h)


def test_tokens_have_unique_ids_and_the_configured_lifetime():
    (t1, ttl), (t2, _) = create_access_token("u"), create_access_token("u")
    c1, c2 = (jwt.decode(t, options={"verify_signature": False}) for t in (t1, t2))
    assert c1["jti"] != c2["jti"] and ttl == settings.access_token_ttl_minutes * 60


def test_user_store_rejects_duplicates_and_ids_spicedb_would_refuse():
    store = UserStore(":memory:")
    store.create_user("erin", PASSWORD)
    with pytest.raises(UserExistsError):
        store.create_user("erin", PASSWORD)
    for bad in ["", "has space", "a@b.com", "x" * 65]:
        with pytest.raises(ValueError):
            store.create_user(bad, PASSWORD)


def test_user_store_forgets_expired_revocations():
    store = UserStore(":memory:")
    store.revoke_token("old", int(time.time()) - 10)
    store.revoke_token("new", int(time.time()) + 100)  # purges the expired row
    assert store.is_revoked("new") and not store.is_revoked("old")


@pytest.mark.req("FR-1")
@pytest.mark.parametrize("user_id,is_admin", [("boss", True), ("alice", False)])
def test_me_says_who_the_caller_is(user_id, is_admin):
    app.dependency_overrides[get_spice_client] = lambda: FakeSpice(admins={"boss"})
    try:
        r = client.get("/auth/me", headers=auth_headers(user_id))
        assert r.status_code == 200 and r.json() == {"user_id": user_id, "is_admin": is_admin}
        assert client.get("/auth/me").status_code == 401
    finally:
        app.dependency_overrides.clear()
