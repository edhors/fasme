from typing import Any, Dict, List

from authzed.api.v1 import (
    CheckBulkPermissionsRequest,
    CheckBulkPermissionsRequestItem,
    CheckPermissionResponse,
    ObjectReference,
    SubjectReference,
)

from .access_guard_schema import PERMISSION_VIEW, RESOURCE_TYPE, SUBJECT_TYPE


class AccessGuard:
    def get_allowed_doc_ids(
        self,
        user_id: str,
        candidates: List[Dict[str, Any]],
        client: Any,
    ) -> List[str]:
        if not candidates:
            return []

        doc_ids = self._extract_doc_ids(candidates)
        if not doc_ids:
            return []

        items = []
        for doc_id in doc_ids:
            items.append(
                CheckBulkPermissionsRequestItem(
                    resource=ObjectReference(object_type=RESOURCE_TYPE, object_id=doc_id),
                    permission=PERMISSION_VIEW,
                    subject=SubjectReference(
                        object=ObjectReference(object_type=SUBJECT_TYPE, object_id=user_id)
                    ),
                )
            )

        request = CheckBulkPermissionsRequest(items=items)
        response = client.CheckBulkPermissions(request)

        allowed_doc_ids = []
        for i, pair in enumerate(response.pairs):
            if (
                pair.item.permissionship
                == CheckPermissionResponse.Permissionship.PERMISSIONSHIP_HAS_PERMISSION
            ):
                allowed_doc_ids.append(doc_ids[i])

        return allowed_doc_ids

    def _extract_doc_ids(self, candidates: List[Dict[str, Any]]) -> List[str]:
        seen = set()
        doc_ids = []
        for item in candidates:
            doc_id = item.get("doc_id")
            if doc_id and doc_id not in seen:
                seen.add(doc_id)
                doc_ids.append(str(doc_id))
        return doc_ids
