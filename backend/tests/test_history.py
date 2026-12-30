import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api import analyses
from app.db import make_engine
from app.db.models import Analysis, Base
from app.db.repository import purge_expired
from tests.conftest import new_token
from tests.files import LINES, make_docx

URL = "/api/v1/analyses"


def upload(api, lines=LINES, **data):
    return api.post(URL, files={"file": ("r.docx", make_docx(lines))}, data=data)


def as_other_browser():
    return {"X-Owner-Token": new_token()}


def test_saved_report_can_be_listed_opened_and_deleted(api):
    report = upload(api, job_title="Developer").json()

    assert [item["id"] for item in api.get(URL).json()] == [report["id"]]
    assert api.get(f"{URL}/{report['id']}").json() == report
    assert api.delete(f"{URL}/{report['id']}").status_code == 204
    assert api.get(f"{URL}/{report['id']}").status_code == 404
    assert api.get(URL).json() == []


def test_another_browser_cannot_see_or_delete_a_report(api):
    report = upload(api).json()
    stranger = as_other_browser()

    assert api.get(URL, headers=stranger).json() == []
    assert api.get(f"{URL}/{report['id']}", headers=stranger).status_code == 404
    assert api.delete(f"{URL}/{report['id']}", headers=stranger).status_code == 404
    assert api.get(f"{URL}/{report['id']}").status_code == 200


def test_identical_upload_returns_the_saved_report(api):
    content = make_docx()
    first = api.post(URL, files={"file": ("r.docx", content)})
    second = api.post(URL, files={"file": ("r.docx", content)})

    assert (first.status_code, second.status_code) == (201, 200)
    assert second.json()["id"] == first.json()["id"]
    different_job = api.post(URL, files={"file": ("r.docx", content)}, data={"job_title": "Other"})
    assert different_job.status_code == 201


def test_identical_uploads_at_the_same_time_both_get_a_working_link(api, monkeypatch):
    content = make_docx()
    analyze, both_analyzed = analyses.analyze, threading.Barrier(2)

    def analyze_together(*args):
        report = analyze(*args)
        both_analyzed.wait(timeout=10)  # so neither finds the other's saved report
        return report

    monkeypatch.setattr(analyses, "analyze", analyze_together)
    with ThreadPoolExecutor(2) as pool:
        uploads = [pool.submit(api.post, URL, files={"file": ("r.docx", content)}) for _ in "ab"]
    reports = [upload.result().json() for upload in uploads]

    for report in reports:
        opened = api.get(f"{URL}/{report['id']}")
        assert opened.status_code == 200
        assert opened.json()["id"] == report["id"]
    assert [item["id"] for item in api.get(URL).json()] == [reports[0]["id"]]
    assert reports[1]["id"] == reports[0]["id"]


def test_newest_report_comes_first_and_limit_applies(api):
    upload(api, job_title="first")
    upload(api, job_title="second")

    assert [item["job_title"] for item in api.get(URL).json()] == ["second", "first"]
    assert len(api.get(URL, params={"limit": 1}).json()) == 1
    assert api.get(URL, params={"limit": 0}).status_code == 422


def after(item):
    return {"before": item["created_at"], "before_id": item["id"]}


def test_every_report_is_reached_page_by_page(api, database_url):
    ids = [upload(api, job_title=str(number)).json()["id"] for number in range(5)]
    engine = make_engine(database_url)
    with Session(engine) as session:
        # The same time for all, so only the id can tell the pages apart.
        mine = Analysis.id.in_([uuid.UUID(one) for one in ids])
        session.execute(update(Analysis).where(mine).values(created_at=datetime.now(UTC)))
        session.commit()
    engine.dispose()

    seen, cursor = [], {}
    while page := api.get(URL, params={"limit": 2, **cursor}).json():
        seen += [item["id"] for item in page]
        cursor = after(page[-1])

    assert seen == sorted(ids, key=uuid.UUID, reverse=True)


def test_the_next_page_survives_a_delete_and_skips_expired_and_foreign_reports(api, database_url):
    oldest, expired, newest = [upload(api, job_title=title).json() for title in "abc"]
    engine = make_engine(database_url)
    with Session(engine) as session:
        row = Analysis.id == uuid.UUID(expired["id"])
        session.execute(update(Analysis).where(row).values(expires_at=datetime.now(UTC)))
        session.commit()
    engine.dispose()
    cursor = after(api.get(URL, params={"limit": 1}).json()[0])
    api.delete(f"{URL}/{newest['id']}")

    assert [item["id"] for item in api.get(URL, params=cursor).json()] == [oldest["id"]]
    assert api.get(URL, params=cursor, headers=as_other_browser()).json() == []


@pytest.mark.parametrize(
    "params",
    [
        {"before": "2026-01-01T00:00:00Z"},
        {"before_id": str(uuid.UUID(int=0))},
        {"before": "2026-01-01T00:00:00", "before_id": str(uuid.UUID(int=0))},
    ],
)
def test_half_a_cursor_or_a_time_without_a_zone_is_refused(api, params):
    response = api.get(URL, params=params)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_expired_reports_are_hidden_then_purged(api, database_url):
    content = make_docx()
    report = api.post(URL, files={"file": ("r.docx", content)}).json()
    report_id = uuid.UUID(report["id"])
    engine = make_engine(database_url)
    with Session(engine) as session:
        past = datetime.now(UTC) - timedelta(seconds=1)
        session.execute(update(Analysis).where(Analysis.id == report_id).values(expires_at=past))
        session.commit()

        assert api.get(f"{URL}/{report_id}").status_code == 404
        assert api.get(URL).json() == []
        # The same file again works although the old row is still there.
        again = api.post(URL, files={"file": ("r.docx", content)})
        assert again.status_code == 201
        assert api.get(f"{URL}/{again.json()['id']}").json() == again.json()

        newer = Analysis.id == uuid.UUID(again.json()["id"])
        session.execute(update(Analysis).where(newer).values(expires_at=past))
        session.commit()
        purge_expired(session)
        assert session.scalar(select(Analysis).where(newer)) is None
    engine.dispose()


def test_only_the_hash_of_the_token_and_no_resume_text_are_stored(api, database_url):
    report = upload(api, [*LINES, "A private sentence that is not evidence."]).json()
    engine = make_engine(database_url)
    with Session(engine) as session:
        row = session.get(Analysis, uuid.UUID(report["id"]))

        assert api.headers["X-Owner-Token"] not in row.owner_hash
        assert len(row.owner_hash) == 64
        assert "private sentence" not in str(row.report)
        assert "example.com" not in str(row.report)
    engine.dispose()


@pytest.mark.parametrize("token", [None, "short", "x" * 200, "has spaces " * 5])
def test_requests_need_a_valid_token(api, token):
    api.headers.pop("X-Owner-Token")
    headers = {} if token is None else {"X-Owner-Token": token}

    response = api.get(URL, headers=headers)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "MISSING_OWNER_TOKEN"


def test_migrations_match_the_models(database_url):
    engine = make_engine(database_url)
    with engine.connect() as connection:
        differences = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    engine.dispose()

    assert differences == []
