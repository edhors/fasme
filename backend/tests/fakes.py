"""In-memory fakes so the suite needs no Chroma, SpiceDB, embeddings or LLM."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from authzed.api.v1 import (
    CheckBulkPermissionsPair,
    CheckBulkPermissionsResponse,
    CheckBulkPermissionsResponseItem,
    CheckPermissionResponse,
)

P = CheckPermissionResponse.Permissionship


def _matches(meta: dict, where: dict | None) -> bool:
    if not where:
        return True
    return all(meta.get(k) == v for k, v in where.items())


class FakeCollection:
    """Mimics the parts of chromadb.Collection the app uses."""

    def __init__(self):
        self.rows: list[dict[str, Any]] = []
        self.query_results: dict | None = None  # preset for VectorSearch tests
        self.last_query_kwargs: dict | None = None

    # -- writes
    def add(self, ids, documents, metadatas):
        for i, d, m in zip(ids, documents, metadatas):
            self.rows.append({"id": i, "document": d, "metadata": dict(m)})

    def delete(self, where=None, ids=None):
        self.rows = [
            r for r in self.rows
            if not (_matches(r["metadata"], where) if where else r["id"] in (ids or []))
        ]

    # -- reads
    def get(self, where=None, limit=None, include=None):
        rows = [r for r in self.rows if _matches(r["metadata"], where)]
        if limit is not None:
            rows = rows[:limit]
        return {
            "ids": [r["id"] for r in rows],
            "documents": [r["document"] for r in rows],
            "metadatas": [r["metadata"] for r in rows],
        }

    def count(self):
        return len(self.rows)

    def query(self, query_embeddings, n_results):
        self.last_query_kwargs = {"query_embeddings": query_embeddings, "n_results": n_results}
        return self.query_results


class FakeVectorStore:
    """Stand-in for langchain_chroma.Chroma."""

    def __init__(self):
        self._collection = FakeCollection()
        self.add_calls: list[int] = []  # batch sizes, to verify batching

    def add_documents(self, docs):
        self.add_calls.append(len(docs))
        self._collection.add(
            ids=[f"uuid-{len(self._collection.rows) + i}" for i in range(len(docs))],
            documents=[d.page_content for d in docs],
            metadatas=[d.metadata for d in docs],
        )

    def get(self, where=None, limit=None):
        return self._collection.get(where=where, limit=limit)

    def delete(self, where=None):
        self._collection.delete(where=where)


class FakeSpice:
    """Stand-in for the authzed client. `allowed` = doc ids the user may view."""

    def __init__(self, allowed=None, permissionship=None, fail_writes=False, admins=None):
        self.allowed = set(allowed or [])
        self.admins = set(admins or [])  # user ids that are platform admins
        self.permissionship = permissionship  # force one answer for every item
        self.fail_writes = fail_writes
        self.write_requests = []
        self.delete_requests = []
        self.check_requests = []

    def WriteRelationships(self, request):
        if self.fail_writes:
            raise RuntimeError("SpiceDB unavailable")
        self.write_requests.append(request)
        return SimpleNamespace()

    def DeleteRelationships(self, request):
        self.delete_requests.append(request)
        return SimpleNamespace()

    def CheckPermission(self, request):
        self.check_requests.append(request)
        is_admin = (
            request.resource.object_type == "platform"
            and request.permission == "is_admin"
            and request.subject.object.object_id in self.admins
        )
        return CheckPermissionResponse(
            permissionship=P.PERMISSIONSHIP_HAS_PERMISSION
            if is_admin
            else P.PERMISSIONSHIP_NO_PERMISSION
        )

    def CheckBulkPermissions(self, request):
        self.check_requests.append(request)
        pairs = []
        for item in request.items:
            if self.permissionship is not None:
                p = self.permissionship
            else:
                p = (
                    P.PERMISSIONSHIP_HAS_PERMISSION
                    if item.resource.object_id in self.allowed
                    else P.PERMISSIONSHIP_NO_PERMISSION
                )
            pairs.append(
                CheckBulkPermissionsPair(
                    request=item,
                    item=CheckBulkPermissionsResponseItem(permissionship=p),
                )
            )
        return CheckBulkPermissionsResponse(pairs=pairs)

    # helpers for assertions
    def written(self):
        """Flattened (resource, relation, subject) strings from all writes."""
        out = []
        for req in self.write_requests:
            for u in req.updates:
                r = u.relationship
                out.append(
                    f"{r.resource.object_type}:{r.resource.object_id}#{r.relation}"
                    f"@{r.subject.object.object_type}:{r.subject.object.object_id}"
                )
        return out
