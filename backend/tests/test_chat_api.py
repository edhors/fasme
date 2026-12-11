"""Chat endpoint contract (FR-4, FR-8..10, NFR-7). The LLM is replaced by a fake orchestrator."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from modules.chat.api import router
from modules.chat.dependencies import get_orchestrator
from modules.chat.orchestrator_tools import current_sources, current_user_id
from tests.helpers import auth_headers

H = auth_headers("alice")


class FakeOrchestrator:
    def __init__(self, answer="Annual leave is 30 days."):
        self.answer, self.seen_user, self.messages = answer, [], []

    def ask(self, message):
        self.seen_user.append(current_user_id.get())
        self.messages.append(message)
        return self.answer


@pytest.fixture
def env():
    orch = FakeOrchestrator()
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_orchestrator] = lambda: orch
    return TestClient(app, raise_server_exceptions=False), orch


@pytest.mark.req("FR-4", "Chat-1A")
def test_question_returns_answer(env):
    client, orch = env
    r = client.post("/chat", headers=H, json={"message": "How many leave days?"})
    assert r.status_code == 200 and r.json()["answer"] == "Annual leave is 30 days."
    assert orch.messages == ["How many leave days?"]


@pytest.mark.req("FR-1", "FR-12")
def test_user_id_is_visible_to_retrieval_during_the_request_and_reset_after(env):
    client, orch = env
    client.post("/chat", headers=H, json={"message": "hi"})
    assert orch.seen_user == ["alice"]
    assert current_user_id.get() is None


@pytest.mark.req("FR-12", "Sec-1A")
def test_consecutive_users_do_not_leak_identity_into_each_other(env):
    client, orch = env
    client.post("/chat", headers=auth_headers("alice"), json={"message": "1"})
    client.post("/chat", headers=auth_headers("bob"), json={"message": "2"})
    assert orch.seen_user == ["alice", "bob"]


@pytest.mark.req("FR-4", "Usab-1A")
@pytest.mark.parametrize("body", [{}, {"message": ""}, {"msg": "x"}])
def test_empty_or_malformed_message_gets_422(env, body):
    client, orch = env
    assert client.post("/chat", headers=H, json=body).status_code == 422
    assert orch.messages == []


@pytest.mark.req("FR-1")
def test_chat_requires_a_user(env):
    client, _ = env
    assert client.post("/chat", json={"message": "hi"}).status_code == 401


@pytest.mark.req("FR-4")
def test_orchestrator_failure_returns_500_not_a_hang_or_leak(env):
    client, orch = env
    orch.ask = lambda m: (_ for _ in ()).throw(RuntimeError("LLM down"))
    r = client.post("/chat", headers=H, json={"message": "hi"})
    assert r.status_code == 500 and "LLM down" not in r.text
    assert current_user_id.get() is None


@pytest.mark.req("FR-8", "FR-9", "FR-10", "NFR-7", "Cite-1A")
def test_response_contains_structured_sources(env):
    client, _ = env
    assert "sources" in client.post("/chat", headers=H, json={"message": "hi"}).json()


@pytest.mark.req("FR-8", "Cite-1A")
@pytest.mark.parametrize("answer,shown", [
    ("I don't have the answer to that question.", 0),
    ("I don\u2019t have the answer to that question", 0),
    ("Annual leave is 30 days.", 1),
])
def test_sources_are_dropped_when_there_is_no_answer(env, answer, shown):
    client, orch = env

    def ask(message):
        current_sources.get().append(
            {"doc_id": "d", "source_name": "Pay.pdf", "page": 1, "chunk_id": "d_0", "excerpt": "x"}
        )
        return answer

    orch.ask = ask
    r = client.post("/chat", headers=H, json={"message": "hi"})
    assert len(r.json()["sources"]) == shown
