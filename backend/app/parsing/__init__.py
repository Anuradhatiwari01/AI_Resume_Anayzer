import io
import re
import unicodedata
import zipfile
from collections.abc import Iterator
from pathlib import Path

import pdfplumber
from docx import Document
from docx.table import Table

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

    text = clean_text(text)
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

    document = Document(io.BytesIO(content))
    # Contact details are often in the page header.
    headers = [line for section in document.sections for line in _lines(section.header)]
    footers = [line for section in document.sections for line in _lines(section.footer)]
    lines = [*dict.fromkeys(headers), *_lines(document), *dict.fromkeys(footers)]
    return "\n".join(lines)


def _lines(container) -> Iterator[str]:
    """Text lines of a document, header or table cell, in reading order."""
    for block in container.iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                # A merged cell is returned once per column it covers.
                for cell in {cell._tc: cell for cell in row.cells}.values():
                    yield from _lines(cell)
            continue
        # Word keeps list bullets in the style or numbering, not in the text.
        style = block.style.name if block.style is not None else ""
        properties = block._p.pPr
        is_list = style.startswith("List") or (
            properties is not None and properties.numPr is not None
        )
        yield f"• {block.text}" if is_list and block.text else block.text


def clean_text(text: str) -> str:
    """Make text from different files look alike."""
    text = unicodedata.normalize("NFKC", text)  # joined letters such as "ﬁ" become "fi"
    text = text.replace("(cid:127)", "•")
    text = re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", text)  # words split across lines
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()
