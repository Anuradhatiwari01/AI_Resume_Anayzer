import io
import re
import zipfile
from pathlib import Path

import pdfplumber
from docx import Document

from app.errors import AppError

MAX_BYTES = 5 * 1024 * 1024
MAX_PDF_PAGES = 10
MAX_DOCX_UNZIPPED_BYTES = 20 * 1024 * 1024
MIN_TEXT_CHARS = 200


def extract_text(content: bytes, file_name: str) -> str:
    """Return the text of a PDF or DOCX file, or raise AppError."""
    if len(content) > MAX_BYTES:
        raise AppError("FILE_TOO_LARGE", "The file is larger than 5 MB.")

    suffix = Path(file_name).suffix.lower()
    if suffix == ".pdf" and content.startswith(b"%PDF-"):
        reader = _read_pdf
    elif suffix == ".docx" and content.startswith(b"PK"):
        reader = _read_docx
    else:
        raise AppError("INVALID_FILE_TYPE", "Only PDF and DOCX files are supported.")

    try:
        text = reader(content)
    except AppError:
        raise
    except Exception as error:
        # The parsing libraries raise many unrelated types for damaged files.
        raise AppError(
            "UNREADABLE_FILE", "The file could not be read. It may be damaged."
        ) from error

    text = re.sub(r"[ \t]+", " ", text).strip()
    if len(text) < MIN_TEXT_CHARS:
        raise AppError(
            "NO_TEXT_FOUND",
            "Almost no text was found. Scanned or image-only resumes are not supported.",
        )
    return text


def _read_pdf(content: bytes) -> str:
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        if len(pdf.pages) > MAX_PDF_PAGES:
            raise AppError("FILE_TOO_LARGE", f"The PDF has more than {MAX_PDF_PAGES} pages.")
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _read_docx(content: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        if sum(item.file_size for item in archive.infolist()) > MAX_DOCX_UNZIPPED_BYTES:
            raise AppError("FILE_TOO_LARGE", "The document is too large once unpacked.")

    lines = []
    for paragraph in Document(io.BytesIO(content)).paragraphs:
        # Word keeps list bullets in the style, not in the text.
        style = paragraph.style.name if paragraph.style is not None else ""
        prefix = "• " if style.startswith("List") and paragraph.text else ""
        lines.append(prefix + paragraph.text)
    return "\n".join(lines)
