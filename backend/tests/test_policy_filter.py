"""FR-11 / FR-12 / FR-13: policy filtering of ranked candidates."""
import pytest

from modules.retrieval.policy_filter import PolicyFilter


def cand(doc, chunk, score):
    return {"doc_id": doc, "chunk_id": chunk, "score": score}


@pytest.mark.req("FR-13", "Sec-3B")
def test_unauthorized_top_ranked_chunk_is_dropped_and_next_permitted_is_used():
    candidates = [cand("secret", "secret_0", 0.1), cand("public", "public_0", 0.5)]
    assert PolicyFilter(top_k=1).filter(candidates, ["public"]) == ["public_0"]


@pytest.mark.req("FR-13")
def test_top_k_is_applied_after_filtering_not_before():
    """Three best matches are forbidden; the permitted ones must still be returned."""
    candidates = [cand("x", "x_0", 0.1), cand("x", "x_1", 0.2), cand("x", "x_2", 0.3),
                  cand("ok", "ok_0", 0.9), cand("ok", "ok_1", 1.0)]
    assert PolicyFilter(top_k=2).filter(candidates, ["ok"]) == ["ok_0", "ok_1"]


@pytest.mark.req("FR-11", "FR-12")
def test_no_allowed_documents_returns_nothing():
    assert PolicyFilter().filter([cand("a", "a_0", 0.1)], []) == []


@pytest.mark.req("FR-7", "FR-13")
def test_no_candidates_returns_nothing():
    assert PolicyFilter().filter([], ["a"]) == []


@pytest.mark.req("FR-12")
def test_document_id_matching_is_exact_not_prefix():
    candidates = [cand("hr-secret", "hr-secret_0", 0.1)]
    assert PolicyFilter().filter(candidates, ["hr"]) == []


@pytest.mark.req("FR-5")
def test_results_are_sorted_best_score_first_and_limited_to_top_k():
    candidates = [cand("a", "a_2", 0.9), cand("a", "a_0", 0.1), cand("a", "a_1", 0.5)]
    assert PolicyFilter(top_k=2).filter(candidates, ["a"]) == ["a_0", "a_1"]


@pytest.mark.req("FR-5")
def test_chunks_without_ids_are_skipped():
    candidates = [{"doc_id": "a", "chunk_id": "", "score": 0.1}, cand("a", "a_1", 0.2)]
    assert PolicyFilter().filter(candidates, ["a"]) == ["a_1"]


@pytest.mark.req("FR-12")
def test_get_filtered_candidates_returns_comma_string():
    candidates = [cand("a", "a_0", 0.1), cand("a", "a_1", 0.2)]
    assert PolicyFilter().get_filtered_candidates(candidates, ["a"]) == "a_0, a_1"
    assert PolicyFilter().get_filtered_candidates(candidates, []) == ""
