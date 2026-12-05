from pydantic import BaseModel


class DocumentOut(BaseModel):
    doc_id: str
    source_name: str  # original file name; the doc_id if none was stored
    chunks: int
