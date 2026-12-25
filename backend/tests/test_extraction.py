from datetime import date

import pytest

from app.extraction.education import find_degrees
from app.extraction.experience import experience_years
from app.extraction.sections import split_sections
from app.extraction.skills import find_skills
from app.parsing import clean_text

TODAY = date(2026, 6, 15)


def test_splits_sections_including_inline_content():
    text = (
        "Test Person\nWork Experience\nBuilt things\nSkills: Python, Go\nEducation & Courses\nB.Sc"
    )

    assert split_sections(text) == {
        "experience": "Built things",
        "skills": "Python, Go",
        "education": "B.Sc",
    }


def test_a_sentence_about_experience_is_not_a_heading():
    assert split_sections("Experience with many tools and teams") == {}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Wrote C++ and C# services", ["C++", "C#"]),
        ("JavaScript front end", ["JavaScript"]),
        ("Deployed on postgres and k8s.", ["PostgreSQL", "Kubernetes"]),
        ("Built apps with Node.js", ["Node.js"]),
    ],
)
def test_finds_skills_and_aliases_without_partial_matches(text, expected):
    assert find_skills(text) == expected


def test_ambiguous_words_count_only_in_the_skills_section():
    prose = "I excel at teamwork, express ideas well and go beyond the rest."

    assert find_skills(prose) == ["Teamwork"]
    assert {"Go", "Excel", "R"} <= set(find_skills(prose, skills_section="Go, R, Excel"))


@pytest.mark.parametrize(
    ("text", "years"),
    [
        ("Jan 2023 - Mar 2023", 0.2),
        ("2023 - 2025", 2.0),
        ("06/2024 - Present", 2.1),
        ("Jan 2020 – Dec 2021\nJune 2021 to Dec 2022", 3.0),  # overlap counted once
        ("March 2030 - Present", None),
        ("Led a team of 12", None),
    ],
)
def test_experience_years(text, years):
    assert experience_years(text, TODAY) == years


@pytest.mark.parametrize(
    ("text", "degrees"),
    [
        ("B.Tech in Computer Science", ["Bachelor's"]),
        ("MBA, 2024; BBA, 2022", ["Master's", "Bachelor's"]),
        ("Master of Science", ["Master's"]),
        ("Class XII, 2019", []),
    ],
)
def test_degrees(text, degrees):
    assert find_degrees(text) == degrees


def test_cleans_extracted_text():
    assert clean_text("Proﬁle\ndevel-\nopment   work\n\n\n\n(cid:127) item") == (
        "Profile\ndevelopment work\n\n• item"
    )
