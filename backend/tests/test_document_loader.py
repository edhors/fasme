"""Ingest-1A / Ingest-1B: file loading and rejection (FR-14, FR-15, FR-16)."""
import pytest

from modules.ingestion.document_loader import (
    DocumentLoader,
    DocumentLoadError,
    UnsupportedFileTypeError,
)
from tests.helpers import make_docx, make_pdf

loader = DocumentLoader()


def write(tmp_path, name, data):
    p = tmp_path / name
    p.write_bytes(data if isinstance(data, bytes) else data.encode())
    return p


@pytest.mark.req("FR-14", "FR-15", "Ingest-1A")
def test_txt_is_loaded_with_doc_id_and_source_type(tmp_path):
    docs = loader.load(write(tmp_path, "leave.txt", "Annual leave is 30 days."), doc_id="leave-policy")
    assert docs[0].page_content == "Annual leave is 30 days."
    assert docs[0].metadata["doc_id"] == "leave-policy"
    assert docs[0].metadata["source_type"] == "txt"


@pytest.mark.req("FR-16")
def test_doc_id_defaults_to_file_stem_and_is_stripped(tmp_path):
    p = write(tmp_path, "handbook.md", "# Handbook")
    assert loader.load(p)[0].metadata["doc_id"] == "handbook"
    assert loader.load(p, doc_id="  padded  ")[0].metadata["doc_id"] == "padded"


@pytest.mark.req("FR-14", "FR-15", "Ingest-1A")
def test_pdf_text_is_extracted(tmp_path):
    docs = loader.load(write(tmp_path, "policy.pdf", make_pdf("Overtime rate is 1.5 times")), doc_id="p")
    assert "Overtime rate" in docs[0].page_content
    assert docs[0].metadata["source_type"] == "pdf"
    assert "page" in docs[0].metadata  # page locator for citations (FR-9, FR-16)


@pytest.mark.req("FR-14", "FR-15")
def test_docx_text_is_extracted(tmp_path):
    docs = loader.load(write(tmp_path, "p.docx", make_docx("Ramadan hours are reduced")), doc_id="d")
    assert "Ramadan hours" in docs[0].page_content


@pytest.mark.req("FR-14")
def test_supported_formats_include_pdf_and_text():
    assert {".pdf", ".txt"} <= set(loader.supported_suffixes)


@pytest.mark.req("FR-14", "Ingest-1B")
@pytest.mark.parametrize("name", ["virus.exe", "movie.mp4", "noextension", "archive.zip"])
def test_unsupported_types_are_rejected(tmp_path, name):
    with pytest.raises(UnsupportedFileTypeError) as err:
        loader.load(write(tmp_path, name, b"data"))
    assert "Allowed" in str(err.value)  # clear message, lists allowed types


@pytest.mark.req("FR-14")
def test_suffix_check_is_case_insensitive(tmp_path):
    assert loader.load(write(tmp_path, "NOTES.TXT", "hello"), doc_id="n")


@pytest.mark.req("FR-15", "NFR-2")
@pytest.mark.parametrize("content", ["", "   \n\t  "])
def test_empty_or_blank_file_is_rejected(tmp_path, content):
    with pytest.raises(DocumentLoadError, match="No extractable text"):
        loader.load(write(tmp_path, "empty.txt", content))


@pytest.mark.req("FR-15", "NFR-2")
def test_non_utf8_text_is_rejected_with_clear_message(tmp_path):
    with pytest.raises(DocumentLoadError, match="UTF-8"):
        loader.load(write(tmp_path, "latin.txt", b"caf\xe9 \xff\xfe"))


@pytest.mark.req("FR-15", "NFR-2", "Sec-4A")
def test_corrupt_pdf_is_rejected_not_crashed(tmp_path):
    with pytest.raises(DocumentLoadError):
        loader.load(write(tmp_path, "bad.pdf", b"this is not a pdf"))


@pytest.mark.req("FR-15", "NFR-2", "Sec-4A")
def test_corrupt_docx_is_rejected_not_crashed(tmp_path):
    with pytest.raises(DocumentLoadError):
        loader.load(write(tmp_path, "bad.docx", b"not a zip file"))


@pytest.mark.req("FR-14")
def test_extra_loader_can_be_registered(tmp_path):
    from langchain_community.document_loaders import TextLoader

    custom = DocumentLoader(extra_loaders={".LOG": lambda p: TextLoader(p, encoding="utf-8")})
    assert ".log" in custom.supported_suffixes
    assert custom.load(write(tmp_path, "a.log", "line"), doc_id="a")
