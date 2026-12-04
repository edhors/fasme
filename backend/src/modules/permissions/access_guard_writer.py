from typing import Any, Dict, List

from authzed.api.v1 import (
    ObjectReference,
    Relationship,
    RelationshipUpdate,
    SubjectReference,
    WriteRelationshipsRequest,
)

from .access_guard_schema import (
    PLATFORM_ID,
    RELATION_ADMIN,
    RELATION_HIGHER_CLEARANCE,
    RELATION_MEMBER,
    RELATION_REQUIRED_CLEARANCE,
    RELATION_VIEWER_DEPT,
    RELATION_VIEWER_PROJECT,
    RESOURCE_TYPE_CLEARANCE,
    RESOURCE_TYPE_DOCUMENT,
    RESOURCE_TYPE_PLATFORM,
    RESOURCE_TYPE_ROLE,
    SUBJECT_TYPE,
)

TOUCH = RelationshipUpdate.Operation.OPERATION_TOUCH
DELETE = RelationshipUpdate.Operation.OPERATION_DELETE


def _require(item: Dict[str, Any], *fields: str) -> List[str]:
    """Return the values of `fields`; reject missing or blank ones loudly.

    Silently skipping a bad row would report success while writing nothing.
    """
    values = []
    for field in fields:
        value = item.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"'{field}' is required and must not be blank")
        values.append(value)
    return values


def _relationship(
    operation: Any,
    resource_type: str,
    resource_id: str,
    relation: str,
    subject_type: str,
    subject_id: str,
) -> RelationshipUpdate:
    return RelationshipUpdate(
        operation=operation,
        relationship=Relationship(
            resource=ObjectReference(object_type=resource_type, object_id=resource_id),
            relation=relation,
            subject=SubjectReference(
                object=ObjectReference(object_type=subject_type, object_id=subject_id)
            ),
        ),
    )


class AccessGuardWriter:
    # ---- role membership -------------------------------------------------
    def write_role_members(self, relationships: List[Dict[str, Any]], client: Any) -> Any:
        return self._role_members(TOUCH, relationships, client)

    def delete_role_members(self, relationships: List[Dict[str, Any]], client: Any) -> Any:
        return self._role_members(DELETE, relationships, client)

    def _role_members(self, operation: Any, relationships, client: Any) -> Any:
        updates = []
        for item in relationships:
            role_id, user_id = _require(item, "role_id", "user_id")
            updates.append(
                _relationship(
                    operation, RESOURCE_TYPE_ROLE, role_id, RELATION_MEMBER, SUBJECT_TYPE, user_id
                )
            )
        return self._send(updates, client)

    # ---- clearance membership --------------------------------------------
    def write_clearance_members(self, relationships: List[Dict[str, Any]], client: Any) -> Any:
        return self._clearance_members(TOUCH, relationships, client)

    def delete_clearance_members(self, relationships: List[Dict[str, Any]], client: Any) -> Any:
        return self._clearance_members(DELETE, relationships, client)

    def _clearance_members(self, operation: Any, relationships, client: Any) -> Any:
        updates = []
        for item in relationships:
            clearance_id, user_id = _require(item, "clearance_id", "user_id")
            updates.append(
                _relationship(
                    operation,
                    RESOURCE_TYPE_CLEARANCE,
                    clearance_id,
                    RELATION_MEMBER,
                    SUBJECT_TYPE,
                    user_id,
                )
            )
        return self._send(updates, client)

    # ---- clearance hierarchy ---------------------------------------------
    def write_clearance_hierarchy(self, relationships: List[Dict[str, Any]], client: Any) -> Any:
        return self._clearance_hierarchy(TOUCH, relationships, client)

    def delete_clearance_hierarchy(self, relationships: List[Dict[str, Any]], client: Any) -> Any:
        return self._clearance_hierarchy(DELETE, relationships, client)

    def _clearance_hierarchy(self, operation: Any, relationships, client: Any) -> Any:
        updates = []
        for item in relationships:
            higher_id, lower_id = _require(item, "higher_clearance_id", "lower_clearance_id")
            # Schema: effective_member = member + higher_clearance->effective_member,
            # so the LOWER clearance points at the HIGHER one.
            updates.append(
                _relationship(
                    operation,
                    RESOURCE_TYPE_CLEARANCE,
                    lower_id,
                    RELATION_HIGHER_CLEARANCE,
                    RESOURCE_TYPE_CLEARANCE,
                    higher_id,
                )
            )
        return self._send(updates, client)

    # ---- document access -------------------------------------------------
    def write_document_access(self, relationships: List[Dict[str, Any]], client: Any) -> Any:
        updates = []
        for item in relationships:
            document_id, dept_id, project_id, clearance_id = _require(
                item,
                "document_id",
                "viewer_dept_role_id",
                "viewer_project_role_id",
                "required_clearance_id",
            )
            updates.append(
                _relationship(
                    TOUCH,
                    RESOURCE_TYPE_DOCUMENT,
                    document_id,
                    RELATION_VIEWER_DEPT,
                    RESOURCE_TYPE_ROLE,
                    dept_id,
                )
            )
            updates.append(
                _relationship(
                    TOUCH,
                    RESOURCE_TYPE_DOCUMENT,
                    document_id,
                    RELATION_VIEWER_PROJECT,
                    RESOURCE_TYPE_ROLE,
                    project_id,
                )
            )
            updates.append(
                _relationship(
                    TOUCH,
                    RESOURCE_TYPE_DOCUMENT,
                    document_id,
                    RELATION_REQUIRED_CLEARANCE,
                    RESOURCE_TYPE_CLEARANCE,
                    clearance_id,
                )
            )
        return self._send(updates, client)

    # ---- platform admin --------------------------------------------------
    def write_platform_admins(self, user_ids: List[str], client: Any) -> Any:
        updates = []
        for user_id in user_ids:
            (user_id,) = _require({"user_id": user_id}, "user_id")
            updates.append(
                _relationship(
                    TOUCH,
                    RESOURCE_TYPE_PLATFORM,
                    PLATFORM_ID,
                    RELATION_ADMIN,
                    SUBJECT_TYPE,
                    user_id,
                )
            )
        return self._send(updates, client)

    # ---- transport -------------------------------------------------------
    def _send(self, updates: List[RelationshipUpdate], client: Any) -> Any:
        if not updates:
            return None
        return client.WriteRelationships(WriteRelationshipsRequest(updates=updates))
