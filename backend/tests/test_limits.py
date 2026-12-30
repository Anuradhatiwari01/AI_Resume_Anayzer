import logging
import random
import uuid
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette.requests import Request

from app.api import analyses
from app.api.limits import client_address
from app.config import Settings
from app.db import make_engine, repository
from app.db.models import UploadUsage
from app.main import create_app
from app.parsing import MAX_BYTES
from tests.conftest import new_token
from tests.files import LINES, make_docx

URL = "/api/v1/analyses"
HEADER = "CF-Connecting-IP"


def new_address() -> str:
    """A /64 no earlier run has used today, as counts stay in the database."""
    return f"2001:db8:{random.randrange(65536):x}:{random.randrange(65536):x}::1"


@pytest.fixture
def limited(database_url):
    settings = Settings(
        _env_file=None,
        database_url=database_url,
        groq_api_key=None,
        uploads_per_day=2,
        client_ip_header=HEADER,
    )
    with TestClient(create_app(settings), headers={"X-Owner-Token": new_token()}) as client:
        yield client


def upload(client, address: str, content: bytes, **headers):
    files = {"file": ("resume.docx", content)}
    return client.post(URL, files=files, headers={HEADER: address, **headers})


def test_limits_new_reports_for_one_address(limited):
    address = new_address()
    # Built once: a DOCX holds the time it was written, so a rebuilt one is a new file.
    one, two, three = (make_docx([*LINES, word]) for word in ("one", "two", "three"))
    assert upload(limited, address, one).status_code == 201
    assert upload(limited, address, two).status_code == 201

    refused = upload(limited, address, three)

    assert refused.status_code == 429
    assert refused.json()["error"]["code"] == "RATE_LIMITED"
    assert 0 < int(refused.headers["Retry-After"]) <= 86_401
    # A new browser token does not give a new allowance.
    again = upload(limited, address, three, **{"X-Owner-Token": new_token()})
    assert again.status_code == 429
    # Saved reports, history, the health check and other visitors are not affected.
    assert upload(limited, address, one).status_code == 200
    assert len(limited.get(URL).json()) == 2
    assert limited.get("/api/v1/health", headers={HEADER: address}).status_code == 200
    assert upload(limited, new_address(), three).status_code == 201


@pytest.mark.parametrize(
    ("content", "status"),
    [
        (b"plain text", 415),
        (b"PK" + bytes(MAX_BYTES), 413),
    ],
    ids=["wrong type", "too large"],
)
def test_a_file_refused_without_reading_costs_nothing(limited, content, status):
    address = new_address()
    # More than the daily uploads and the free rejections together.
    for _ in range(5):
        assert upload(limited, address, content).status_code == status

    for word in ("one", "two"):
        assert upload(limited, address, make_docx([*LINES, word])).status_code == 201


@pytest.mark.parametrize(
    "bad",
    [b"PK but not a real document", make_docx(["Too short"])],
    ids=["damaged", "no text"],
)
def test_a_few_unreadable_files_cost_no_upload(limited, bad):
    address = new_address()
    for _ in range(2):
        assert upload(limited, address, bad).status_code == 422

    for word in ("one", "two"):
        assert upload(limited, address, make_docx([*LINES, word])).status_code == 201


def test_repeated_unreadable_files_are_limited(limited):
    address = new_address()
    bad = make_docx(["Too short"])
    # Two free rejections, then two that use up the day's uploads.
    for _ in range(4):
        assert upload(limited, address, bad).status_code == 422

    assert upload(limited, address, bad).status_code == 429
    assert upload(limited, address, make_docx()).status_code == 429


def request_from(host: str, headers: dict[str, str]) -> Request:
    raw = [(name.lower().encode(), value.encode()) for name, value in headers.items()]
    return Request({"type": "http", "client": (host, 1), "headers": raw})


@pytest.mark.parametrize(
    ("headers", "trusted", "expected"),
    [
        ({HEADER: "203.0.113.7"}, HEADER, "203.0.113.7"),
        # Without a trusted proxy the header is only what the visitor claims.
        ({HEADER: "203.0.113.7"}, "", "10.0.0.1"),
        ({}, HEADER, "10.0.0.1"),
        ({HEADER: "2001:db8:1:2:aaaa::1"}, HEADER, "2001:db8:1:2::/64"),
        ({HEADER: "2001:db8:1:2:bbbb::9"}, HEADER, "2001:db8:1:2::/64"),
    ],
)
def test_client_address(headers, trusted, expected):
    assert client_address(request_from("10.0.0.1", headers), trusted) == expected


def test_counts_are_dropped_after_their_day(database_url):
    client_hash = uuid.uuid4().hex * 2
    engine = make_engine(database_url)
    with Session(engine) as session:
        old = date(2000, 1, 1)
        assert repository.reserve_upload(session, client_hash, 1, old)
        assert not repository.reserve_upload(session, client_hash, 1, old)

        repository.purge_expired(session)

        mine = UploadUsage.client_hash == client_hash
        assert session.scalar(select(func.count()).select_from(UploadUsage).where(mine)) == 0
    engine.dispose()


def test_a_crash_is_logged_without_the_error_message(api, monkeypatch, caplog):
    private = "test.person@example.com worked at Example Labs"

    def broken(*args):
        raise ValueError(private)

    monkeypatch.setattr(analyses, "analyze", broken)
    with caplog.at_level(logging.INFO):
        response = api.post(URL, files={"file": ("resume.docx", make_docx([*LINES, new_token()]))})

    assert response.status_code == 500
    assert "unhandled ValueError" in caplog.text
    assert "in broken" in caplog.text
    assert "Example Labs" not in caplog.text
    assert "test.person" not in caplog.text
