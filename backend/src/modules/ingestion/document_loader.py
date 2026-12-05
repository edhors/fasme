from pathlib import Path
from typing import Callable, Dict, FrozenSet, List, Optional, Union

from langchain_community.document_loaders import (
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document


class UnsupportedFileTypeError(ValueError):
    """The file suffix has no registered loader."""


class DocumentLoadError(ValueError):
    """The file could not be read or contained no extractable text."""


LoaderFactory = Callable[[str], BaseLoader]


class DocumentLoader:
    """Loads a file from disk into LangChain Documents, dispatching on suffix.

    Adding a format is one entry in the registry.
    """

    def __init__(self, extra_loaders: Optional[Dict[str, LoaderFactory]] = None):
        self._registry: Dict[str, LoaderFactory] = {
            ".txt": lambda p: TextLoader(p, encoding="utf-8"),
            ".md": lambda p: TextLoader(p, encoding="utf-8"),
            ".pdf": lambda p: PyPDFLoader(p),
            ".docx": lambda p: Docx2txtLoader(p),
        }
        if extra_loaders:
            self._registry.update({k.lower(): v for k, v in extra_loaders.items()})

    @property
    def supported_suffixes(self) -> FrozenSet[str]:
        return frozenset(self._registry)

    def load(
        self,
        file_path: Union[str, Path],
        doc_id: Optional[str] = None,
        source_name: Optional[str] = None,
    ) -> List[Document]:
        path = Path(file_path)
        suffix = path.suffix.lower()
        factory = self._registry.get(suffix)
        if factory is None:
            raise UnsupportedFileTypeError(
                f"Unsupported file type '{suffix}'. Allowed: {sorted(self._registry)}"
            )

        try:
            documents = factory(str(path)).load()
        except Exception as exc:  # pypdf / zipfile / docx2txt raise varied types
            # TextLoader wraps UnicodeDecodeError in a RuntimeError.
            if isinstance(exc, UnicodeDecodeError) or isinstance(
                exc.__cause__, UnicodeDecodeError
            ):
                raise DocumentLoadError("File must be UTF-8 text") from exc
            raise DocumentLoadError(f"Could not read {suffix} file: {exc}") from exc

        documents = [d for d in documents if d.page_content and d.page_content.strip()]
        if not documents:
            raise DocumentLoadError("No extractable text found in file")

        resolved_id = (doc_id if doc_id is not None else path.stem).strip()
        # What citations show. Never the on-disk path, which may be a server temp file.
        name = source_name or path.name
        for doc in documents:
            doc.metadata = {} if doc.metadata is None else dict(doc.metadata)
            doc.metadata["doc_id"] = resolved_id
            doc.metadata["source_type"] = suffix.lstrip(".")
            doc.metadata["source"] = doc.metadata["source_name"] = name
        return documents
