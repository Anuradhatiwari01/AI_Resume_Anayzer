import json

import pytest

from app.api import analyses
from app.parsing import MAX_BYTES
from export_openapi import TARGET
from tests.files import LINES, make_docx, make_padded_docx, make_pdf, make_table_docx


def upload(api, name: str, content: bytes):
    return api.post("/api/v1/analyses", files={"file": (name, content)})


@pytest.mark.parametrize(("name", "build"), [("resume.pdf", make_pdf), ("resume.docx", make_docx)])
def test_analyzes_pdf_and_docx(api, name, build):
    response = upload(api, name, build())

    assert response.status_code == 201
    report = response.json()
    assert report["file_name"] == name
    assert report["score_type"] == "resume_quality"
    passed = {check["id"] for check in report["checks"] if check["passed"]}
    assert {"email", "phone", "experience_section", "education_section", "skills_section"} <= passed
    assert {"bullets", "quantified_bullets"} <= passed
    # Only the length check fails: the sample is shorter than 150 words.
    assert report["overall_score"] == 90


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("plain.pdf", make_pdf()),
        ("plain.docx", make_docx()),
        ("table.docx", make_table_docx()),
    ],
    ids=["pdf", "docx", "table-with-header"],
)
def test_reads_facts_from_each_layout(api, name, content):
    report = upload(api, name, content).json()

    assert report["overall_score"] == 90
    assert {"Python", "FastAPI", "PostgreSQL", "Git", "Linux", "REST APIs"} <= set(
        report["resume"]["skills"]
    )
    assert report["resume"]["experience_years"] == 2.0
    assert report["resume"]["degrees"] == ["Bachelor's"]


def test_two_column_pdf_still_yields_skills(api):
    # Reading order mixes the columns (a known limit), but words stay whole.
    main, side = LINES[:9], ["Skills", "Python, Docker", "Redis"]

    report = upload(api, "columns.pdf", make_pdf(main, right=side)).json()

    assert {"Python", "Docker", "Redis", "FastAPI"} <= set(report["resume"]["skills"])


def test_oversized_request_is_refused_before_reading(api):
    response = api.post("/api/v1/analyses", content=b"0" * (MAX_BYTES * 2))

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_score_follows_the_content(api):
    plain = ["I am a hard working person looking for a good opportunity in a company."] * 4

    report = upload(api, "weak.docx", make_docx(plain)).json()

    assert report["overall_score"] == 0


@pytest.mark.parametrize(
    ("name", "content", "status", "code"),
    [
        ("notes.txt", b"hello", 415, "INVALID_FILE_TYPE"),
        ("fake.pdf", b"not a pdf", 415, "INVALID_FILE_TYPE"),
        ("broken.pdf", b"%PDF-1.4 broken", 422, "UNREADABLE_FILE"),
        ("broken.docx", b"PK broken", 422, "UNREADABLE_FILE"),
        ("empty.docx", make_docx([]), 422, "NO_TEXT_FOUND"),
        ("scan.pdf", make_pdf([]), 422, "NO_TEXT_FOUND"),
        ("huge.pdf", b"%PDF-" + b"0" * MAX_BYTES, 413, "FILE_TOO_LARGE"),
        ("long.pdf", make_pdf(LINES, pages=11), 413, "FILE_TOO_LARGE"),
    ],
    ids=[
        "extension",
        "signature",
        "bad-pdf",
        "bad-docx",
        "no-text",
        "scanned",
        "too-big",
        "too-long",
    ],
)
def test_rejects_bad_files(api, name, content, status, code):
    response = upload(api, name, content)

    assert response.status_code == status
    error = response.json()["error"]
    assert error["code"] == code
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_missing_file_uses_the_same_error_shape(api):
    response = api.post("/api/v1/analyses")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_unexpected_failure_hides_details(api, monkeypatch):
    def explode(*_):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(analyses, "analyze", explode)

    response = upload(api, "resume.docx", make_docx())

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL"
    assert "secret" not in response.text


def test_frontend_schema_is_current(api):
    committed = json.loads(TARGET.read_text(encoding="utf-8"))

    assert committed == api.app.openapi(), "Run: python export_openapi.py"


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("one-page.pdf", make_pdf([*LINES, *["Kept the order service running. " * 4] * 400])),
        ("ten-pages.pdf", make_pdf([*LINES, *["Kept the order service running. " * 4] * 40], 10)),
        ("long.docx", make_docx([*LINES, *["Kept the order service running. " * 4] * 400])),
    ],
    ids=["one-packed-page", "many-full-pages", "docx"],
)
def test_refuses_far_more_text_than_a_resume(api, name, content):
    response = upload(api, name, content)

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "FILE_TOO_LARGE"


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("shapes.pdf", make_pdf(shapes=25_000)),
        ("tags.docx", make_padded_docx(600_000)),
    ],
    ids=["pdf-shapes", "docx-tags"],
)
def test_refuses_a_small_file_that_is_costly_to_read(api, name, content):
    assert len(content) < MAX_BYTES

    response = upload(api, name, content)

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "FILE_TOO_LARGE"
