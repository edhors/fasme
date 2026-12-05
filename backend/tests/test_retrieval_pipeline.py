"""End to end retrieval (real VectorSearch + AccessGuard + PolicyFilter + ChunkFetcher,
fake store/SpiceDB/embedder). Covers FR-5, FR-7, FR-11 to FR-13, FR-20, Chat-1B, Perm-1A/1B."""
import sys
import types

import pytest

from modules.permissions.access_guard import AccessGuard
from modules.retrieval.chunk_fetcher import PolicyFilterChunkFetcher
from modules.retrieval.policy_filter import PolicyFilter
from modules.retrieval.vector_search import VectorSearch
from tests.fakes import FakeSpice, FakeVectorStore


class Encoder:
    def embed_query(self, text):
        return [0.1, 0.2]


def build(rows, allowed, ranking):
    """rows: [(doc_id, chunk_id, text)], ranking: [(chunk_id, distance)] best first."""
    store = FakeVectorStore()
    for doc, chunk, text in rows:
        store._collection.rows.append({"id": chunk, "document": text, "metadata": {"doc_id": doc, "chunk_id": chunk}})
    by_chunk = {c: d for c, d in ranking}
    meta = {r["metadata"]["chunk_id"]: r["metadata"] for r in store._collection.rows}
    store._collection.query_results = {
        "ids": [[c for c, _ in ranking]],
        "distances": [[d for _, d in ranking]],
        "metadatas": [[meta[c] for c, _ in ranking]],
    }
    spice = FakeSpice(allowed=allowed)
    fake_clients = types.SimpleNamespace(
        query_encoder=Encoder(),
        vector_search=VectorSearch(vector_store=store),
        access_guard=AccessGuard(),
        spice_client=spice,
        policy_filter=PolicyFilter(top_k=2),
        chunk_fetcher=PolicyFilterChunkFetcher(store),
    )
    return fake_clients, spice


@pytest.fixture
def run(monkeypatch):
    from modules.chat import orchestrator_tools as ot

    def _run(rows, allowed, ranking, user="alice", **kwargs):
        clients, spice = build(rows, allowed, ranking)
        monkeypatch.setitem(sys.modules, "core.clients", clients)
        import core
        monkeypatch.setattr(core, "clients", clients, raising=False)
        token = ot.current_user_id.set(user)
        try:
            return ot.retrieve_context.invoke({"query": "leave?", **kwargs}), spice
        finally:
            ot.current_user_id.reset(token)

    return _run


ROWS = [("secret", "secret_0", "CEO salary is 1M"), ("hr", "hr_0", "Annual leave is 30 days")]


@pytest.mark.req("FR-13", "Chat-1B", "Sec-3B")
def test_forbidden_best_match_never_reaches_the_llm_context(run):
    out, _ = run(ROWS, allowed={"hr"}, ranking=[("secret_0", 0.05), ("hr_0", 0.4)])
    assert "Annual leave" in out
    assert "CEO salary" not in out


@pytest.mark.req("FR-12", "Perm-1A")
def test_permitted_user_gets_the_document(run):
    out, _ = run(ROWS, allowed={"secret", "hr"}, ranking=[("secret_0", 0.05), ("hr_0", 0.4)])
    assert "CEO salary" in out and "Annual leave" in out


@pytest.mark.req("FR-7", "Chat-2A")
def test_user_with_no_access_gets_empty_context(run):
    out, _ = run(ROWS, allowed=set(), ranking=[("secret_0", 0.05), ("hr_0", 0.4)])
    assert out == ""


@pytest.mark.req("FR-7", "Chat-2A")
def test_nothing_within_threshold_gives_empty_context(run):
    out, _ = run(ROWS, allowed={"hr"}, ranking=[("hr_0", 1.9)])
    assert out == ""


@pytest.mark.req("FR-5")
def test_custom_threshold_is_honoured(run):
    out, _ = run(ROWS, allowed={"hr"}, ranking=[("hr_0", 0.9)], threshold=0.5)
    assert out == ""


@pytest.mark.req("FR-20", "Perm-1B")
def test_revocation_takes_effect_on_next_request(run):
    out1, spice = run(ROWS, allowed={"hr"}, ranking=[("hr_0", 0.4)])
    assert "Annual leave" in out1
    out2, _ = run(ROWS, allowed=set(), ranking=[("hr_0", 0.4)])
    assert out2 == ""


@pytest.mark.req("FR-1", "FR-12")
def test_retrieval_checks_permissions_for_the_requesting_user(run):
    _, spice = run(ROWS, allowed={"hr"}, ranking=[("hr_0", 0.4)], user="bob")
    assert spice.check_requests[0].subject.object.object_id == "bob"


@pytest.mark.req("FR-1", "Sec-2A")
def test_retrieval_without_a_user_is_refused(monkeypatch):
    # core.clients connects to Chroma/SpiceDB on import, so inject a fake first.
    import core
    from modules.chat import orchestrator_tools as ot

    fake = types.SimpleNamespace()
    monkeypatch.setitem(sys.modules, "core.clients", fake)
    monkeypatch.setattr(core, "clients", fake, raising=False)
    assert ot.current_user_id.get() is None
    with pytest.raises(ValueError, match="user_id not set"):
        ot.retrieve_context.invoke({"query": "x"})


@pytest.mark.req("FR-5", "NFR-1")
def test_top_k_argument_limits_the_number_of_chunks(run):
    rows = [("hr", f"hr_{i}", f"text number {i}") for i in range(3)]
    out, _ = run(rows, allowed={"hr"}, ranking=[("hr_0", 0.1), ("hr_1", 0.2), ("hr_2", 0.3)], top_k=1)
    assert out.count("Content:") == 1


@pytest.mark.req("FR-5", "FR-13")
def test_closer_forbidden_chunks_do_not_crowd_out_permitted_ones(run):
    rows = [("secret", f"secret_{i}", "CEO salary") for i in range(5)] + ROWS[1:]
    ranking = [(f"secret_{i}", 0.1) for i in range(5)] + [("hr_0", 0.4)]
    out, _ = run(rows, allowed={"hr"}, ranking=ranking)
    assert "Annual leave" in out and "CEO salary" not in out
