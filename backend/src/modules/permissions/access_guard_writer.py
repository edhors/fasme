from typing import Any, Dict, List

from authzed.api.v1 import (
    ObjectReference,
    Relationship,
    RelationshipUpdate,
    SubjectReference,
    WriteRelationshipsRequest,
)

from .access_guard_schema import (
    RELATION_HIGHER_CLEARANCE,
    RELATION_MEMBER,
    RELATION_REQUIRED_CLEARANCE,
    RELATION_VIEWER_DEPT,
    RELATION_VIEWER_PROJECT,
    RESOURCE_TYPE_CLEARANCE,
    RESOURCE_TYPE_DOCUMENT,
    RESOURCE_TYPE_ROLE,
    SUBJECT_TYPE,
)


class AccessGuardWriter:
    def write_role_members(
        self,
        relationships: List[Dict[str, Any]],
        client: Any,
    ) -> Any:
        updates = []
        for item in relationships:
            role_id = item.get("role_id")
            user_id = item.get("user_id")
            if not role_id or not user_id:
                continue
            updates.append(
                RelationshipUpdate(
                    operation=RelationshipUpdate.Operation.OPERATION_TOUCH,
                    relationship=Relationship(
                        resource=ObjectReference(
                            object_type=RESOURCE_TYPE_ROLE, object_id=role_id
                        ),
                        relation=RELATION_MEMBER,
                        subject=SubjectReference(
                            object=ObjectReference(
                                object_type=SUBJECT_TYPE, object_id=user_id
                            )
                        ),
                    ),
                )
            )
        if not updates:
            return None
        return client.WriteRelationships(WriteRelationshipsRequest(updates=updates))

    def write_clearance_members(
        self,
        relationships: List[Dict[str, Any]],
        client: Any,
    ) -> Any:
        updates = []
        for item in relationships:
            clearance_id = item.get("clearance_id")
            user_id = item.get("user_id")
            if not clearance_id or not user_id:
                continue
            updates.append(
                RelationshipUpdate(
                    operation=RelationshipUpdate.Operation.OPERATION_TOUCH,
                    relationship=Relationship(
                        resource=ObjectReference(
                            object_type=RESOURCE_TYPE_CLEARANCE,
                            object_id=clearance_id,
                        ),
                        relation=RELATION_MEMBER,
                        subject=SubjectReference(
                            object=ObjectReference(
                                object_type=SUBJECT_TYPE, object_id=user_id
                            )
                        ),
                    ),
                )
            )
        if not updates:
            return None
        return client.WriteRelationships(WriteRelationshipsRequest(updates=updates))

    def write_clearance_hierarchy(
        self,
        relationships: List[Dict[str, Any]],
        client: Any,
    ) -> Any:
        updates = []
        for item in relationships:
            higher_clearance_id = item.get("higher_clearance_id")
            lower_clearance_id = item.get("lower_clearance_id")
            if not higher_clearance_id or not lower_clearance_id:
                continue
            updates.append(
                RelationshipUpdate(
                    operation=RelationshipUpdate.Operation.OPERATION_TOUCH,
                    relationship=Relationship(
                        resource=ObjectReference(
                            object_type=RESOURCE_TYPE_CLEARANCE,
                            object_id=higher_clearance_id,
                        ),
                        relation=RELATION_HIGHER_CLEARANCE,
                        subject=SubjectReference(
                            object=ObjectReference(
                                object_type=RESOURCE_TYPE_CLEARANCE,
                                object_id=lower_clearance_id,
                            )
                        ),
                    ),
                )
            )
        if not updates:
            return None
        return client.WriteRelationships(WriteRelationshipsRequest(updates=updates))

    def write_document_access(
        self,
        relationships: List[Dict[str, Any]],
        client: Any,
    ) -> Any:
        updates = []
        for item in relationships:
            document_id = item.get("document_id")
            viewer_dept_role_id = item.get("viewer_dept_role_id")
            viewer_project_role_id = item.get("viewer_project_role_id")
            required_clearance_id = item.get("required_clearance_id")

            if not all(
                [
                    document_id,
                    viewer_dept_role_id,
                    viewer_project_role_id,
                    required_clearance_id,
                ]
            ):
                continue

            updates.append(
                RelationshipUpdate(
                    operation=RelationshipUpdate.Operation.OPERATION_TOUCH,
                    relationship=Relationship(
                        resource=ObjectReference(
                            object_type=RESOURCE_TYPE_DOCUMENT,
                            object_id=document_id,
                        ),
                        relation=RELATION_VIEWER_DEPT,
                        subject=SubjectReference(
                            object=ObjectReference(
                                object_type=RESOURCE_TYPE_ROLE,
                                object_id=viewer_dept_role_id,
                            )
                        ),
                    ),
                )
            )
            updates.append(
                RelationshipUpdate(
                    operation=RelationshipUpdate.Operation.OPERATION_TOUCH,
                    relationship=Relationship(
                        resource=ObjectReference(
                            object_type=RESOURCE_TYPE_DOCUMENT,
                            object_id=document_id,
                        ),
                        relation=RELATION_VIEWER_PROJECT,
                        subject=SubjectReference(
                            object=ObjectReference(
                                object_type=RESOURCE_TYPE_ROLE,
                                object_id=viewer_project_role_id,
                            )
                        ),
                    ),
                )
            )
            updates.append(
                RelationshipUpdate(
                    operation=RelationshipUpdate.Operation.OPERATION_TOUCH,
                    relationship=Relationship(
                        resource=ObjectReference(
                            object_type=RESOURCE_TYPE_DOCUMENT,
                            object_id=document_id,
                        ),
                        relation=RELATION_REQUIRED_CLEARANCE,
                        subject=SubjectReference(
                            object=ObjectReference(
                                object_type=RESOURCE_TYPE_CLEARANCE,
                                object_id=required_clearance_id,
                            )
                        ),
                    ),
                )
            )

        if not updates:
            return None
        return client.WriteRelationships(WriteRelationshipsRequest(updates=updates))
