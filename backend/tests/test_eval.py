import json

import pytest

from app.config import BACKEND_DIR
from app.extraction.sections import HEADINGS
from eval.score import BASELINE, SPLITS, drops, labelled_sections, load, skill_set, table


@pytest.fixture(params=SPLITS)
def split(request) -> dict:
    return load(request.param)


def test_every_labelled_heading_is_in_its_text(split):
    for case in split["resumes"]:
        lines = [line.strip() for line in case["text"]]
        for heading, section in case["headings"].items():
            assert section in {None, *HEADINGS}, case["name"]
            assert any(line == heading or line.startswith(f"{heading}:") for line in lines), (
                f"{case['name']}: {heading}"
            )


def test_the_set_is_large_enough_and_names_are_unique():
    cases = [case for split in SPLITS for kind in load(split).values() for case in kind]

    assert 30 <= len(cases) <= 50
    assert len({case["name"] for case in cases}) == len(cases)


def test_alternatives_match_in_any_order_case_and_alias():
    assert skill_set(["Java | python | Postgres"]) == skill_set(["PostgreSQL | Python | Java"])
    assert skill_set(["Python | Java"]) != skill_set(["Python", "Java"])


def test_lines_belong_to_the_heading_above_them():
    lines = ["Test Person", "Skills: Python", "SQL", "Interests", "Chess"]

    found = labelled_sections(lines, {"Skills": "skills", "Interests": None})

    assert sorted(found) == [("skills", "Python"), ("skills", "SQL")]


def test_a_number_below_the_baseline_is_reported():
    baseline = {"tune": {"job years right": 80.0, "resume years right": 50.0}}

    dropped = drops({"tune": {"job years right": 79.9, "resume years right": 60.0}}, baseline)

    assert dropped == ["tune: job years right fell from 80.0 to 79.9"]


def test_the_docs_show_the_recorded_baseline():
    docs = (BACKEND_DIR.parent / "docs" / "TESTING_STRATEGY.md").read_text(encoding="utf-8")

    assert table(json.loads(BASELINE.read_text(encoding="utf-8"))) in docs
