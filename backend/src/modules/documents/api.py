import tempfile
from pathlib import Path, PureWindowsPath
from typing import Annotated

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
from modules.permissions.access_guard import AccessGuard
from modules.permissions.access_guard_schema import RESOURCE_TYPE_DOCUMENT
from modules.permissions.dependencies import (
    get_access_guard,
    get_access_writer,
    require_admin,
)
from shared.schemas.document_schema import DocumentOut
from shared.schemas.types import ObjectId

router = APIRouter(prefix="/documents", tags=["documents"])


def _display_name(filename: str) -> str:
    """Client file name reduced to a printable base name (it ends up in the LLM prompt)."""
    base = PureWindowsPath(filename).name  # splits on both / and \\
    return "".join(c for c in base if c.isprintable())[:200]


@router.post("", response_model=DocumentOut, status_code=201)
def upload_document(
    file: Annotated[UploadFile, File()],
    doc_id: Annotated[ObjectId, Form()],
    viewer_dept_role_id: Annotated[ObjectId, Form()],
    viewer_project_role_id: Annotated[ObjectId, Form()],
    required_clearance_id: Annotated[ObjectId, Form()],
    _admin_id: str = Depends(require_admin),
    chunker=Depends(get_chunker),
    indexer=Depends(get_indexer),
    writer=Depends(get_access_writer),
    spice=Depends(get_spice_client),
) -> DocumentOut:
    suffix = Path(file.filename or "").suffix.lower()
    allowed = chunker.supported_suffixes
    if suffix not in allowed:
        raise HTTPException(415, f"Unsupported file type. Allowed: {sorted(allowed)}")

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
            result = indexer.ingest_file(
                path,
                doc_id=doc_id,
                on_exists="error",
                source_name=_display_name(file.filename or ""),
            )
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
    return DocumentOut(
        doc_id=result.doc_id,
        source_name=_display_name(file.filename or "") or result.doc_id,
        chunks=result.chunks,
    )


@router.get("", response_model=list[DocumentOut])
def list_documents(
    user_id: str = Depends(get_current_user_id),
    store=Depends(get_vector_store),
    spice=Depends(get_spice_client),
    guard: AccessGuard = Depends(get_access_guard),
) -> list[DocumentOut]:
    counts: dict[str, int] = {}
    names: dict[str, str] = {}
    for meta in store._collection.get(include=["metadatas"])["metadatas"]:
        key = (meta or {}).get("doc_id")
        if key:
            counts[key] = counts.get(key, 0) + 1
            names.setdefault(key, str(meta.get("source_name") or key))
    # Only list documents this user may view (SpiceDB is the source of truth).
    allowed = set(
        guard.get_allowed_doc_ids(user_id, [{"doc_id": doc_id} for doc_id in counts], spice)
    )
    return [
        DocumentOut(doc_id=k, source_name=names[k], chunks=v)
        for k, v in sorted(counts.items())
        if k in allowed
    ]


@router.delete("/{doc_id}", status_code=204)
def delete_document(
    doc_id: str,
    _admin_id: str = Depends(require_admin),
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
