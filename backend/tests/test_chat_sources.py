"""Sources travel from the retrieval tool to the HTTP response through a real agent."""
import sys
import types

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

import core
from modules.chat import orchestrator_tools as ot
from modules.chat.api import router
from modules.chat.dependencies import get_orchestrator
from modules.chat.orchestrator import Orchestrator
from modules.retrieval.chunk_fetcher import PolicyFilterChunkFetcher
from modules.retrieval.policy_filter import PolicyFilter
from tests.fakes import FakeVectorStore
from tests.helpers import auth_headers


class ToolCallingFake(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


@pytest.mark.req("FR-8", "FR-9", "NFR-7", "Cite-1A")
def test_only_permitted_chunks_are_returned_as_sources(monkeypatch):
    store = FakeVectorStore()
    store._collection.add(
        ids=["1", "2"],
        documents=["Annual leave is 30 days.", "Salary table"],
        metadatas=[
            {"doc_id": "hr", "chunk_id": "hr_0", "source_name": "Leave.pdf", "page": 0},
            {"doc_id": "pay", "chunk_id": "pay_0", "source_name": "Pay.pdf"},
        ],
    )
    candidates = [
        {"doc_id": "pay", "chunk_id": "pay_0", "score": 0.1},
        {"doc_id": "hr", "chunk_id": "hr_0", "score": 0.2},
    ]
    fake = types.SimpleNamespace(
        query_encoder=types.SimpleNamespace(embed_query=lambda text: [0.0]),
        vector_search=types.SimpleNamespace(search=lambda *a, **k: candidates),
        access_guard=types.SimpleNamespace(list_viewable_doc_ids=lambda *a: ["hr"]),
        policy_filter=PolicyFilter(),
        chunk_fetcher=PolicyFilterChunkFetcher(store),
        spice_client=None,
    )
    monkeypatch.setitem(sys.modules, "core.clients", fake)
    monkeypatch.setattr(core, "clients", fake, raising=False)

    call = {"name": "retrieve_context", "args": {"query": "leave"}, "id": "c1"}
    model = ToolCallingFake(
        messages=iter([AIMessage(content="", tool_calls=[call]), AIMessage(content="30 days")])
    )
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_orchestrator] = lambda: Orchestrator(model, ot.tools, "test")

    r = TestClient(app).post("/chat", headers=auth_headers("alice"), json={"message": "leave?"})
    assert r.json() == {
        "answer": "30 days",
        "sources": [
            {"doc_id": "hr", "source_name": "Leave.pdf", "page": 1, "chunk_id": "hr_0",
             "excerpt": "Annual leave is 30 days."}
        ],
    }
    assert ot.current_sources.get() is None
