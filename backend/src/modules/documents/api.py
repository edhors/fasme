import tempfile
from pathlib import Path

from authzed.api.v1 import (
    DeleteRelationshipsRequest,
    RelationshipFilter,
)
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from core.config import settings
from core.dependencies import get_spice_client, get_vector_store
from modules.auth.dependencies import get_current_user_id
from modules.ingestion.dependencies import get_chunker, get_indexer
from modules.ingestion.document_loader import (
    DocumentLoadError,
    UnsupportedFileTypeError,
)
from modules.ingestion.ingestion_indexer import DocumentExistsError
from modules.permissions.access_guard_schema import RESOURCE_TYPE_DOCUMENT
from modules.permissions.dependencies import get_access_writer
from shared.schemas.document_schema import DocumentOut

router = APIRouter(prefix="/documents", tags=["documents"])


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
) -> DocumentOut:
    suffix = Path(file.filename or "").suffix.lower()
    allowed = chunker.supported_suffixes
    if suffix not in allowed:
        raise HTTPException(415, f"Unsupported file type. Allowed: {sorted(allowed)}")

    doc_id = doc_id.strip()
    if indexer.exists(doc_id):  # cheap early exit before reading the upload
        raise HTTPException(409, f"Document '{doc_id}' already exists")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    data = file.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(413, f"File exceeds {settings.max_upload_mb} MB limit")

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / f"upload{suffix}"  # client filename is never used as a path
        path.write_bytes(data)
        try:
            result = indexer.ingest_file(path, doc_id=doc_id, on_exists="error")
        except UnsupportedFileTypeError as exc:
            raise HTTPException(415, str(exc))
        except DocumentLoadError as exc:
            raise HTTPException(400, str(exc))
        except DocumentExistsError as exc:
            raise HTTPException(409, str(exc))

    # Access rules are written only once the document is indexed. If that fails,
    # drop the chunks so no document is left searchable without permissions.
    try:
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
    except Exception:
        indexer.delete(doc_id)
        raise
    return DocumentOut(doc_id=result.doc_id, chunks=result.chunks)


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
