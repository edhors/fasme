from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class Source(BaseModel):
    doc_id: str
    source_name: str
    page: int | None = None  # 1-based; only formats with pages (PDF)
    chunk_id: str
    excerpt: str  # the retrieved chunk text


class ChatResponse(BaseModel):
    answer: str
    # Chunks retrieved for this answer (permission-filtered).
    sources: list[Source] = Field(default_factory=list)
