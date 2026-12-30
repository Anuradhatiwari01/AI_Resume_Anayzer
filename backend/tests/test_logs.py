import json
import logging
import re

import httpx2
import pytest

from app.llm.advisor import Advisor, Groq
from app.matching import semantic
from tests.files import make_docx

URL = "/api/v1/analyses"

# Made-up words that can only reach a log from the file, its name, the form or the model.
PRIVATE = ("Zorblax", "Quimby", "Vantrellis", "Morvane", "Plimsoll", "Grendlewick")
RESUME = [
    "Zorblax Quimby",
    "zorblax@example.com",
    "Experience",
    "Software Engineer, Vantrellis Labs, 2023 - 2025",
    "- Built Morvane services with Python and FastAPI for internal teams",
    "- Wrote the Morvane billing reports that the finance team reads every week",
    "Education",
    "B.Tech Computer Science, 2022",
    "Skills",
    "Python, FastAPI, PostgreSQL",
]
JOB = (
    "Backend Developer at Plimsoll. Requirements: Python, Docker, Kubernetes, 2+ years.\n"
    "You will run the Plimsoll order services for a small team that ships weekly."
)
REPLY = {
    "resume_skills": [],
    "required_skills": [],
    "preferred_skills": [],
    "shown_skills": [],
    "summary": "Grendlewick built Morvane services at Vantrellis.",
    "suggestions": [],
}
USAGE = {"prompt_tokens": 812, "completion_tokens": 95, "total_tokens": 907}


def answer(content: str, status: int = 200):
    body = {"choices": [{"message": {"content": content}}], "usage": USAGE}
    return lambda _: httpx2.Response(status, json=body)


def upload(api, handler, caplog, reserve=lambda: True) -> tuple[str, str]:
    """One upload with a stand-in model. Returns the request id and everything logged."""
    groq = Groq("test-key", httpx2.Client(transport=httpx2.MockTransport(handler)))
    api.app.state.advisor = Advisor(groq, reserve)
    file = ("Zorblax_Quimby.docx", make_docx(RESUME))
    with caplog.at_level(logging.INFO):
        response = api.post(
            URL, files={"file": file}, data={"job_description": JOB, "job_title": "Plimsoll dev"}
        )
    assert response.status_code == 201, response.text
    return response.headers["X-Request-ID"], caplog.text


def test_one_upload_shows_where_its_time_went(api, caplog):
    request_id, logged = upload(api, answer(json.dumps(REPLY)), caplog)

    for stage in ("parse", "match", "llm_wait"):
        assert re.search(rf"request_id={request_id} stage={stage} ms=\d+", logged)
    # These two come from the model's thread.
    assert re.search(rf"request_id={request_id} llm outcome=ok calls=1 ms=\d+", logged)
    tokens = "prompt_tokens=812 completion_tokens=95 total_tokens=907"
    assert f"request_id={request_id} llm {tokens}" in logged


@pytest.mark.parametrize(
    ("handler", "reserve", "outcome"),
    [
        # A reply that does not fit, and quotes the resume: the validation error would too.
        (answer("Zorblax Quimby at Vantrellis"), lambda: True, "failed calls=2"),
        (answer("Grendlewick", status=429), lambda: True, "refused calls=1"),
        (answer("Grendlewick"), lambda: False, "budget_used_up calls=0"),
    ],
    ids=["bad-reply", "refused", "no-budget"],
)
def test_each_llm_outcome_is_logged_without_content(api, caplog, handler, reserve, outcome):
    request_id, logged = upload(api, handler, caplog, reserve)

    assert f"request_id={request_id} llm outcome={outcome}" in logged
    for private in PRIVATE:
        assert private not in logged


def test_a_successful_upload_logs_no_content(api, caplog):
    _, logged = upload(api, answer(json.dumps(REPLY)), caplog)

    for private in PRIVATE:
        assert private not in logged


def test_a_failed_embedding_is_logged_without_the_error_message(api, caplog, monkeypatch):
    def broken(texts):
        raise ValueError(" ".join(texts))

    monkeypatch.setattr(semantic, "_embed", broken)

    request_id, logged = upload(api, answer(json.dumps(REPLY)), caplog)

    assert f"request_id={request_id} Embedding model unavailable: ValueError" in logged
    assert "in broken" in logged
    for private in PRIVATE:
        assert private not in logged
