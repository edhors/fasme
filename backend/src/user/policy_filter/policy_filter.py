class PolicyFilter:
    def __init__(self, top_k: int = 2):
        self.top_k = top_k

    def filter(
        self,
        candidates: list[dict],
        allowed_doc_ids: list[str],
    ) -> list[str]:
        filtered = self.policy_filter(candidates, allowed_doc_ids)
        selected = self.sort_and_select_top_k(filtered)
        return self.extract_chunk_ids(selected)

    def policy_filter(
        self,
        candidates: list[dict],
        allowed_doc_ids: list[str],
    ) -> list[dict]:
        if not allowed_doc_ids or not candidates:
            return []

        allowed_set = set(allowed_doc_ids)
        return [
            candidate
            for candidate in candidates
            if candidate.get("doc_id") in allowed_set
        ]

    def sort_and_select_top_k(self, candidates: list[dict]) -> list[dict]:
        if not candidates:
            return []

        sorted_candidates = sorted(
            candidates,
            key=lambda x: float(x.get("score", 0)),
            reverse=False,
        )
        return sorted_candidates[: self.top_k]

    def extract_chunk_ids(self, candidates: list[dict]) -> list[str]:
        if not candidates:
            return []
        return [c.get("chunk_id", "") for c in candidates if c.get("chunk_id")]

    def get_filtered_candidates(
        self,
        candidates: list[dict],
        allowed_doc_ids: list[str],
    ) -> str:
        chunk_ids = self.filter(candidates, allowed_doc_ids)
        if not chunk_ids:
            return ""
        return ", ".join(chunk_ids)
