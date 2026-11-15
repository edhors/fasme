import time

from fastapi import APIRouter, Depends

from modules.auth.dependencies import get_current_user_id
from modules.ingestion.dependencies import get_query_encoder
from modules.ingestion.query_encoder import QueryEncoder
from shared.schemas.encoding_schema import EncodeQueryRequest, EncodeQueryResponse

router = APIRouter(prefix="/encode", tags=["encoding"])


@router.post("", response_model=EncodeQueryResponse)
def encode_query(
    body: EncodeQueryRequest,
    _user_id: str = Depends(get_current_user_id),
    encoder: QueryEncoder = Depends(get_query_encoder),
) -> EncodeQueryResponse:
    start = time.perf_counter()
    embedding = encoder.embed_query(body.text)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return EncodeQueryResponse(
        embedding=embedding, dimensions=len(embedding), elapsed_ms=round(elapsed_ms, 2)
    )
