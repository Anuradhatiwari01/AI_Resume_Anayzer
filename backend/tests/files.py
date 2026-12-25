"""Made-up resume files for tests."""

import io
import zipfile

from docx import Document

LINES = [
    "Test Person",
    "test.person@example.com  +91 90000 00000",
    "Experience",
    "Software Engineer, Example Labs, 2023 - 2025",
    "- Built REST APIs with FastAPI used by 4 internal teams",
    "- Cut average response time from 900 ms to 250 ms",
    "- Wrote tests and set up continuous integration",
    "Education",
    "B.Tech Computer Science, 2022",
    "Skills",
    "Python, FastAPI, PostgreSQL, Git, Linux",
]


def make_docx(lines: list[str] = LINES) -> bytes:
    document = Document()
    for line in lines:
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def make_padded_docx(tags: int) -> bytes:
    """A normal resume with empty XML tags added: small on disk, slow to read."""
    source = zipfile.ZipFile(io.BytesIO(make_docx()))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as target:
        for part in source.infolist():
            data = source.read(part)
            if part.filename == "word/document.xml":
                data = data.replace(b"</w:p>", b"<w:r/>" * tags + b"</w:p>", 1)
            target.writestr(part.filename, data)
    return buffer.getvalue()


def make_table_docx(rows: list[str] = LINES) -> bytes:
    """A resume laid out entirely in a table, with the contact line in the header."""
    document = Document()
    document.sections[0].header.paragraphs[0].text = rows[1]
    table = document.add_table(rows=0, cols=1)
    for line in [rows[0], *rows[2:]]:
        table.add_row().cells[0].text = line
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _column(lines: list[str], x: int) -> str:
    escaped = (line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for line in lines)
    return (
        f"BT /F1 11 Tf 14 TL {x} 780 Td " + " ".join(f"({line}) Tj T*" for line in escaped) + " ET"
    )


def make_pdf(
    lines: list[str] = LINES, pages: int = 1, right: list[str] | None = None, shapes: int = 0
) -> bytes:
    """Build a small valid PDF with one line of text per entry."""
    stream = _column(lines, 50)
    if right:
        stream += " " + _column(right, 340)
    stream += " 1 1 2 2 re f" * shapes

    page_ids = [4 + index * 2 for index in range(pages)]
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count {pages} /Kids [{' '.join(f'{i} 0 R' for i in page_ids)}] >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for page_id in page_ids:
        objects.append(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {page_id + 1} 0 R >>"
        )
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")

    body = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, item in enumerate(objects, start=1):
        offsets.append(len(body))
        body += f"{number} 0 obj\n{item}\nendobj\n".encode("latin-1")
    xref = len(body)
    body += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    body += "".join(f"{offset:010d} 00000 n \n" for offset in offsets).encode()
    body += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    )
    return bytes(body)
