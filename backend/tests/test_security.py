"""Attacks on the API: access without rights, brute force, injection and hostile uploads."""
import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from core.dependencies import get_spice_client, get_vector_store
from main import app
from modules.auth.api import router as auth_router
from modules.auth.dependencies import get_login_limiter, get_user_store
from modules.auth.rate_limit import PER_ACCOUNT, PER_ADDRESS, WINDOW_SECONDS, LoginLimiter
from modules.auth.user_store import UserStore
from modules.chat.dependencies import get_orchestrator
from modules.chat.orchestrator import NO_ANSWER, Orchestrator
from modules.ingestion.dependencies import get_chunker, get_indexer, get_query_encoder
from tests.fakes import FakeSpice, FakeVectorStore
from tests.helpers import auth_headers

PUBLIC = {("get", "/health"), ("post", "/auth/login")}
ANY_USER = {("post", "/auth/logout"), ("get", "/auth/me"), ("post", "/chat"), ("post", "/encode"), ("get", "/documents")}
ROUTES = sorted(
    (method, path) for path, ops in app.openapi()["paths"].items() for method in ops
)
PROTECTED = [r for r in ROUTES if r not in PUBLIC]
ADMIN_ONLY = [r for r in PROTECTED if r not in ANY_USER]  # new routes default to admin-only


@pytest.fixture
def api():
    spice = FakeSpice(admins={"root"})
    for dep, fake in [(get_spice_client, spice), (get_vector_store, FakeVectorStore())]:
        app.dependency_overrides[dep] = lambda fake=fake: fake
    for dep in (get_orchestrator, get_indexer, get_chunker, get_query_encoder):
        app.dependency_overrides[dep] = lambda: None
    yield TestClient(app, raise_server_exceptions=False), spice
    app.dependency_overrides.clear()


def url(path):
    return re.sub(r"{[^}]+}", "x", path)


@pytest.mark.req("FR-1", "Sec-2A")
@pytest.mark.parametrize("method,path", PROTECTED)
def test_every_non_public_route_requires_a_token(api, method, path):
    client, spice = api
    assert client.request(method, url(path)).status_code == 401
    assert spice.write_requests == [] and spice.delete_requests == []


@pytest.mark.req("FR-18", "Sec-2A")
@pytest.mark.parametrize("method,path", ADMIN_ONLY)
def test_ordinary_user_cannot_reach_admin_routes(api, method, path):
    client, spice = api
    r = client.request(method, url(path), headers=auth_headers("mallory"))
    assert r.status_code == 403
    assert spice.write_requests == [] and spice.delete_requests == []


@pytest.mark.req("FR-18", "Sec-2A")
def test_user_cannot_grant_themselves_access(api):
    client, spice = api
    body = [{"role_id": "hr", "user_id": "mallory"}]
    r = client.post("/permissions/role-members", headers=auth_headers("mallory"), json=body)
    assert r.status_code == 403 and spice.write_requests == []


@pytest.fixture
def login():
    store = UserStore()
    store.create_user("victim", "a-long-password")
    limiter = LoginLimiter()
    app_ = FastAPI()
    app_.include_router(auth_router)
    app_.dependency_overrides[get_user_store] = lambda: store
    app_.dependency_overrides[get_login_limiter] = lambda: limiter
    client = TestClient(app_)
    return lambda user, password="wrong-password": client.post(
        "/auth/login", json={"user_id": user, "password": password}
    )


@pytest.mark.req("FR-1", "Sec-2A")
def test_password_guessing_is_blocked_even_for_the_right_password(login):
    assert [login("victim").status_code for _ in range(PER_ACCOUNT)] == [401] * PER_ACCOUNT
    r = login("victim", "a-long-password")
    assert r.status_code == 429 and int(r.headers["retry-after"]) > 0


@pytest.mark.req("FR-1", "Sec-2A")
def test_spraying_many_user_ids_is_blocked(login):
    codes = [login(f"user{i}").status_code for i in range(PER_ADDRESS + 1)]
    assert codes == [401] * PER_ADDRESS + [429]


@pytest.mark.req("FR-1")
def test_successful_logins_are_not_limited(login):
    assert {login("victim", "a-long-password").status_code for _ in range(40)} == {200}


@pytest.mark.req("FR-1")
def test_the_block_expires(login):
    now = [0.0]
    limiter = LoginLimiter(clock=lambda: now[0])
    assert [limiter.acquire("ip", "u") for _ in range(PER_ACCOUNT)] == [0] * PER_ACCOUNT
    assert limiter.acquire("ip", "u") > 0
    now[0] = WINDOW_SECONDS + 1
    assert limiter.acquire("ip", "u") == 0


@pytest.mark.req("Sec-2A")
@pytest.mark.parametrize("user_id", ["' OR '1'='1", "victim'--", "x; DROP TABLE users;--", "*", "victim\x00"])
def test_injection_strings_cannot_log_in(login, user_id):
    assert login(user_id, "a-long-password").status_code == 401
    assert login("victim", "a-long-password").status_code == 200


@pytest.mark.req("Sec-2A")
def test_oversized_inputs_are_rejected(login, api):
    assert login("x" * 65).status_code == 422
    client, _ = api
    r = client.post("/chat", headers=auth_headers("mallory"), json={"message": "a" * 4001})
    assert r.status_code == 422


# ---- answers without evidence ------------------------------------------------
def reply(*messages):
    orchestrator = Orchestrator.__new__(Orchestrator)
    orchestrator._require_evidence = True
    return orchestrator.answer([HumanMessage("q"), *messages])


def tool(content, status="success"):
    return ToolMessage(content=content, tool_call_id="1", status=status)


@pytest.mark.req("FR-7", "Chat-2A")
@pytest.mark.parametrize("retrieved", [[], [tool("")], [tool("boom", "error")]])
def test_invented_answers_are_replaced_when_nothing_was_retrieved(retrieved):
    assert reply(*retrieved, AIMessage("Dr. Jane Smith leads it.")) == NO_ANSWER


@pytest.mark.req("FR-5")
def test_answer_is_kept_when_something_was_retrieved():
    assert reply(tool("Source: a\nContent: b"), AIMessage("b")) == "b"
