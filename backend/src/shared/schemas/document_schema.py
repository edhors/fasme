from pydantic import BaseModel


class DocumentOut(BaseModel):
    doc_id: str
    chunks: int
