import io
import re
import threading
import unicodedata
import zipfile
from collections.abc import Callable, Iterator
from itertools import islice
from pathlib import Path

import pdfplumber
import pypdfium2
from docx import Document
from docx.table import Table

from app.errors import AppError

MAX_BYTES = 5 * 1024 * 1024
MAX_PDF_PAGES = 10
MAX_DOCX_UNZIPPED_BYTES = 20 * 1024 * 1024
# A small file can hold millions of shapes or XML tags, which take minutes and too much memory.
MAX_PDF_OBJECTS = 20_000
MAX_DOCX_XML_BYTES = 3 * 1024 * 1024
MIN_TEXT_CHARS = 200
MAX_TEXT_CHARS = 50_000  # far more than a resume holds

# Reading a file is the memory peak of the server, and PDFium is not thread-safe.
_one_at_a_time = threading.Lock()


def check_file(content: bytes, file_name: str) -> Callable[[bytes], str]:
    """Refuse a file by its size, name and first bytes, else return its reader."""
    if len(content) > MAX_BYTES:
        raise AppError("FILE_TOO_LARGE", "The file is larger than 5 MB.")

    suffix = Path(file_name).suffix.lower()
    if suffix == ".pdf" and content.startswith(b"%PDF-"):
        return _read_pdf
    if suffix == ".docx" and content.startswith(b"PK"):
        return _read_docx
    raise AppError("INVALID_FILE_TYPE", "Only PDF and DOCX files are supported.")


def extract_text(content: bytes, file_name: str) -> str:
    """Return the text of a PDF or DOCX file, or raise AppError."""
    reader = check_file(content, file_name)
    try:
        with _one_at_a_time:
            text = reader(content)
    except AppError:
        raise
    except Exception as error:
        # The parsing libraries raise many unrelated types for damaged files.
        raise AppError(
            "UNREADABLE_FILE", "The file could not be read. It may be damaged."
        ) from error

    _check_length(len(text))
    text = clean_text(text)
    if len(text) < MIN_TEXT_CHARS:
        raise AppError(
            "NO_TEXT_FOUND",
            "Almost no text was found. Scanned or image-only resumes are not supported.",
        )
    return text


def _check_length(characters: int) -> None:
    if characters > MAX_TEXT_CHARS:
        raise AppError("FILE_TOO_LARGE", "The file has far more text than a resume.")


def _read_pdf(content: bytes) -> str:
    # PDFium counts the text first: it is light, while pdfplumber on a packed page is not.
    with pypdfium2.PdfDocument(content) as document:
        if len(document) > MAX_PDF_PAGES:
            raise AppError("FILE_TOO_LARGE", f"The PDF has more than {MAX_PDF_PAGES} pages.")
        _check_length(sum(page.get_textpage().count_chars() for page in document))
        objects = (item for page in document for item in page.get_objects())
        if sum(1 for _ in islice(objects, MAX_PDF_OBJECTS + 1)) > MAX_PDF_OBJECTS:
            raise AppError("FILE_TOO_LARGE", "The PDF is too complex for a resume.")

    lines = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            lines.append(page.extract_text() or "")
            page.close()  # or the characters of every page stay in memory
    return "\n".join(lines)


def _read_docx(content: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        parts = archive.infolist()
        if (
            sum(part.file_size for part in parts) > MAX_DOCX_UNZIPPED_BYTES
            or sum(part.file_size for part in parts if part.filename.endswith(".xml"))
            > MAX_DOCX_XML_BYTES
        ):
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
