from typing import Any, Dict, List

from authzed.api.v1 import (
    CheckBulkPermissionsRequest,
    CheckBulkPermissionsRequestItem,
    CheckPermissionRequest,
    CheckPermissionResponse,
    Consistency,
    LookupResourcesRequest,
    ObjectReference,
    SubjectReference,
)
from authzed.api.v1.permission_service_pb2 import LookupPermissionship

from .access_guard_schema import (
    PERMISSION_IS_ADMIN,
    PERMISSION_VIEW,
    PLATFORM_ID,
    RESOURCE_TYPE,
    RESOURCE_TYPE_PLATFORM,
    SUBJECT_TYPE,
)

HAS_PERMISSION = CheckPermissionResponse.Permissionship.PERMISSIONSHIP_HAS_PERMISSION

# Always ask for the newest data: a grant or revoke must apply on the very next request.
FULLY_CONSISTENT = Consistency(fully_consistent=True)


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

        request = CheckBulkPermissionsRequest(items=items, consistency=FULLY_CONSISTENT)
        response = client.CheckBulkPermissions(request)

        allowed_doc_ids = []
        for i, pair in enumerate(response.pairs):
            if pair.item.permissionship == HAS_PERMISSION:
                allowed_doc_ids.append(doc_ids[i])

        return allowed_doc_ids

    def list_viewable_doc_ids(self, user_id: str, client: Any) -> List[str]:
        """Every document the user may view, resolved by SpiceDB in one call."""
        responses = client.LookupResources(
            LookupResourcesRequest(
                consistency=FULLY_CONSISTENT,
                resource_object_type=RESOURCE_TYPE,
                permission=PERMISSION_VIEW,
                subject=SubjectReference(
                    object=ObjectReference(object_type=SUBJECT_TYPE, object_id=user_id)
                ),
            )
        )
        has = LookupPermissionship.LOOKUP_PERMISSIONSHIP_HAS_PERMISSION
        return sorted({r.resource_object_id for r in responses if r.permissionship == has})

    def is_admin(self, user_id: str, client: Any) -> bool:
        response = client.CheckPermission(
            CheckPermissionRequest(
                consistency=FULLY_CONSISTENT,
                resource=ObjectReference(
                    object_type=RESOURCE_TYPE_PLATFORM, object_id=PLATFORM_ID
                ),
                permission=PERMISSION_IS_ADMIN,
                subject=SubjectReference(
                    object=ObjectReference(object_type=SUBJECT_TYPE, object_id=user_id)
                ),
            )
        )
        return response.permissionship == HAS_PERMISSION

    def _extract_doc_ids(self, candidates: List[Dict[str, Any]]) -> List[str]:
        seen = set()
        doc_ids = []
        for item in candidates:
            doc_id = item.get("doc_id")
            if doc_id and doc_id not in seen:
                seen.add(doc_id)
                doc_ids.append(str(doc_id))
        return doc_ids
