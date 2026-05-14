from pathlib import Path
from typing import List, Optional, Union

from langchain_community.document_loaders import TextLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


class IngestionTextChunker:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            add_start_index=True,
        )

    def split_text(self, text: str) -> List[str]:
        return self.splitter.split_text(text)

    def split_documents(self, documents: List[Document]) -> List[Document]:
        return self.splitter.split_documents(documents)

    @staticmethod
    def assign_doc_id(documents: List[Document], doc_id: str) -> None:
        doc_id = doc_id.strip()
        for doc in documents:
            doc.metadata = {} if doc.metadata is None else dict(doc.metadata)
            doc.metadata["doc_id"] = doc_id

    def load_file(
        self,
        file_path: Union[str, Path],
        encoding: str = "utf-8",
        doc_id: Optional[str] = None,
    ) -> List[Document]:
        file_path = Path(file_path)
        documents = TextLoader(str(file_path), encoding=encoding).load()
        self.assign_doc_id(
            documents, doc_id if doc_id is not None else str(file_path.stem)
        )
        return documents

    def load_and_split(
        self, source: Union[str, Path], **load_kwargs
    ) -> List[Document]:
        documents = self.load_file(source, **load_kwargs)
        return self.split_documents(documents)
