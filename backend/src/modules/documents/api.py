import tempfile
from pathlib import Path

from authzed.api.v1 import (
    DeleteRelationshipsRequest,
    RelationshipFilter,
)
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from core.dependencies import get_spice_client, get_vector_store
from modules.auth.dependencies import get_current_user_id
from modules.ingestion.dependencies import get_chunker, get_indexer
from modules.permissions.access_guard_schema import RESOURCE_TYPE_DOCUMENT
from modules.permissions.dependencies import get_access_writer
from shared.schemas.document_schema import DocumentOut

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_SUFFIXES = {".txt", ".md"}


@router.post("", response_model=DocumentOut, status_code=201)
def upload_document(
    file: UploadFile = File(...),
    doc_id: str = Form(...),
    viewer_dept_role_id: str = Form(...),
    viewer_project_role_id: str = Form(...),
    required_clearance_id: str = Form(...),
    _user_id: str = Depends(get_current_user_id),
    chunker=Depends(get_chunker),
    indexer=Depends(get_indexer),
    writer=Depends(get_access_writer),
    spice=Depends(get_spice_client),
    store=Depends(get_vector_store),
) -> DocumentOut:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(400, f"Unsupported file type. Allowed: {sorted(ALLOWED_SUFFIXES)}")

    doc_id = doc_id.strip()
    if store._collection.get(where={"doc_id": doc_id}, limit=1)["ids"]:
        raise HTTPException(409, f"Document '{doc_id}' already exists")

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / f"upload{suffix}"  # client filename is never used as a path
        path.write_bytes(file.file.read())
        try:
            documents = chunker.load_file(path, doc_id=doc_id)
        except UnicodeDecodeError:
            raise HTTPException(400, "File must be UTF-8 text")

    writer.write_document_access(
        [
            {
                "document_id": doc_id,
                "viewer_dept_role_id": viewer_dept_role_id,
                "viewer_project_role_id": viewer_project_role_id,
                "required_clearance_id": required_clearance_id,
            }
        ],
        spice,
    )
    indexer.index(documents)
    count = len(store._collection.get(where={"doc_id": doc_id})["ids"])
    return DocumentOut(doc_id=doc_id, chunks=count)


@router.get("", response_model=list[DocumentOut])
def list_documents(
    _user_id: str = Depends(get_current_user_id),
    store=Depends(get_vector_store),
) -> list[DocumentOut]:
    # TODO: filter by SpiceDB view permission once document metadata lives in a DB.
    counts: dict[str, int] = {}
    for meta in store._collection.get(include=["metadatas"])["metadatas"]:
        key = (meta or {}).get("doc_id")
        if key:
            counts[key] = counts.get(key, 0) + 1
    return [DocumentOut(doc_id=k, chunks=v) for k, v in sorted(counts.items())]


@router.delete("/{doc_id}", status_code=204)
def delete_document(
    doc_id: str,
    _user_id: str = Depends(get_current_user_id),
    spice=Depends(get_spice_client),
    store=Depends(get_vector_store),
) -> None:
    if not store._collection.get(where={"doc_id": doc_id}, limit=1)["ids"]:
        raise HTTPException(404, "Document not found")
    store._collection.delete(where={"doc_id": doc_id})
    spice.DeleteRelationships(
        DeleteRelationshipsRequest(
            relationship_filter=RelationshipFilter(
                resource_type=RESOURCE_TYPE_DOCUMENT, optional_resource_id=doc_id
            )
        )
    )
