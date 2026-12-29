import time
from datetime import date

import pytest

from app.extraction.education import find_degrees
from app.extraction.experience import experience_years
from app.extraction.sections import split_sections
from app.extraction.skills import (
    AMBIGUOUS,
    CAPITALISED,
    KINDS,
    PERSON_NAMES,
    _skills,
    find_skills,
)
from app.matching.skills import IMPLIED_BY
from app.parsing import clean_text
from app.pipeline import read_resume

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


@pytest.mark.parametrize(
    ("heading", "section"),
    [
        ("Internship Experience", "experience"),
        ("Work Experiences", "experience"),
        ("Skills Summary", "skills"),
        ("Technical Proficiency", "skills"),
        ("Academic Qualifications", "education"),
        ("Training", "certifications"),
        ("Volunteering", "achievements"),
        ("Leadership Experience", "achievements"),
    ],
)
def test_reads_other_ways_to_write_a_heading(heading, section):
    assert split_sections(f"{heading}\nSome line") == {section: "Some line"}


@pytest.mark.parametrize(
    "line",
    [
        "Experience with many tools and teams",
        "Work experiences shaped how I test",
        "Internship experience at two firms",
        "Skills summary of the whole team",
        "Technical proficiency in Python",
        "Academic qualifications are listed on request",
        "Training new joiners took two weeks",
        "Volunteering at a shelter taught me patience",
        "Leadership experience gained in college",
    ],
)
def test_an_ordinary_sentence_is_not_a_heading(line):
    assert split_sections(line) == {}


@pytest.mark.parametrize(
    "heading",
    [
        "Interests",
        "Languages Known",
        "Areas of Interest",
        "Area of Interest:",
        "Interests & Hobbies",
        "Languages Known: English, Hindi",
    ],
)
def test_a_heading_of_no_section_ends_the_one_above(heading):
    text = f"Skills\nLinux\n{heading}\nChess\nEducation\nB.Sc"

    assert split_sections(text) == {"skills": "Linux", "education": "B.Sc"}


@pytest.mark.parametrize(
    "line",
    [
        "Interests include chess and music",
        "Languages known to me are English and Hindi",
        "Areas of interest are listed below",
        "Languages Known: C, Python",  # a label inside the section, not a heading
    ],
)
def test_a_line_that_stays_in_its_section(line):
    assert split_sections(f"Skills\n{line}\nGit") == {"skills": f"{line}\nGit"}


def test_relevant_coursework_stays_with_the_studies_and_its_skills_count():
    text = "Education\nB.Tech\nRelevant Coursework\nSQL, Git"

    sections = split_sections(text)

    assert sections == {"education": "B.Tech\nRelevant Coursework\nSQL, Git"}
    assert read_resume(text, sections, TODAY).skills == ["SQL", "Git"]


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


def test_every_name_and_alias_is_found():
    for name, aliases in _skills().items():
        for term in (name, *aliases):
            assert name in find_skills(term, term), term


def test_the_word_lists_name_only_dictionary_skills():
    names = set(_skills())
    terms = [term for name, aliases in _skills().items() for term in (name, *aliases)]

    assert len(terms) == len({term.casefold() for term in terms})
    assert AMBIGUOUS | CAPITALISED <= set(terms)
    assert PERSON_NAMES <= names
    assert set().union(*KINDS, *IMPLIED_BY.values(), IMPLIED_BY) <= names


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Java, Hibernate, OAuth2.0 and JWT", ["Java", "Hibernate", "OAuth", "JWT"]),
        ("Dashboards in Grafana over Prometheus", ["Prometheus", "Grafana"]),
        ("Front end built with Vite", ["Vite"]),
        ("Wrote bash scripts for a MS SQL server", ["Bash", "SQL", "SQL Server"]),
        ("A React-Native app", ["React Native"]),
        ("React and React Native", ["React", "React Native"]),
    ],
)
def test_finds_the_newer_skills(text, expected):
    assert find_skills(text) == expected


def test_new_english_words_do_not_count_in_plain_sentences():
    prose = (
        "At the helm of a hive of activity, a real looker with a swagger and a svelte "
        "mongoose would hibernate, then bash on with unity over a mocha and a cucumber "
        "sandwich at the confluence, as julia the maven sat by a tomcat."
    )

    assert find_skills(prose) == []
    listed = "hibernate, swagger, Helm, Unity, Julia"
    assert set(find_skills("", listed)) == {"Hibernate", "Swagger", "Helm", "Unity", "Julia"}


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
        ("Jan'23 - Mar'24", 1.2),
        ("Jan’23 – Mar’24", 1.2),  # a curly apostrophe, as PDFs often write it
        ("2023 - 25", 2.0),
        ("Tutor, 2023-25 | Pune", 2.0),
        ("15 May 2024 - 15 Jul 2024", 0.2),  # May, June and July
        ("1st May 2024 to 30th July 2024", 0.2),
        ("May - Jul 2025", 0.2),
        ("Dec - Feb 2026", 0.2),  # starts in 2025
        ("Led a team of 12", None),
    ],
)
def test_experience_years(text, years):
    assert experience_years(text, TODAY) == years


@pytest.mark.parametrize(
    "text",
    [
        "Cut load time from 2000 - 15 ms",
        "Raised the limit from 2000-25000 users",
        "Opened ports 2000 - 80",
        "Released on 2008-11-05",
        "Rated 2023 - 25 stars",
        "Budget $2000 - 10",
        "Planned sprints 12 - 15",
        "Marketing - Jun 2025",  # one date, not March to June
    ],
)
def test_a_range_of_numbers_is_not_experience(text):
    assert experience_years(text, TODAY) is None


@pytest.mark.parametrize(
    "start",
    [
        "jan ",
        "jan'",
        "jan -",
        "may - jul ",
        "15 ",
        "2023 -",
        "2023 - 25 ",
        "skills summary &",
        "areas of interest: ",
    ],
)
def test_a_crafted_long_line_is_read_quickly(start):
    # The longest text accepted from a file, as repeats and as one long gap.
    for line in (start * (50_000 // len(start)), start + " " * 50_000 + "!"):
        before = time.perf_counter()
        split_sections(line)
        experience_years(line, TODAY)

        assert time.perf_counter() - before < 1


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
