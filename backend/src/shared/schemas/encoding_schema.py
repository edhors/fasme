from pydantic import BaseModel, Field


class EncodeQueryRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class EncodeQueryResponse(BaseModel):
    embedding: list[float]
    dimensions: int
    elapsed_ms: float
