import json
import time
from pathlib import Path

import pytest

from app.extraction.skills import affirmed, find_skills, mentions
from app.jobs import analyze_job
from app.llm.checking import Reply, check
from app.matching.semantic import work_lines
from app.matching.skills import match_skills
from app.pipeline import analyze
from tests.files import make_docx

QUALITY_SET = json.loads((Path(__file__).parent / "quality_set.json").read_text(encoding="utf-8"))
JOBS = QUALITY_SET["jobs"] + QUALITY_SET["held_out"]
BACKEND = JOBS[0]


def report_for(job: dict, level: str):
    return analyze(make_docx(["Test Person", "test@example.com", *job[level]] * 2),
                   "resume.docx", job["description"])  # fmt: skip


def test_reads_required_preferred_and_years():
    facts = analyze_job(BACKEND["description"])

    assert set(facts.required) == {("Python",), ("FastAPI",), ("SQL",), ("Docker",), ("REST APIs",)}
    assert set(facts.preferred) == {("AWS",), ("Redis",)}
    assert facts.min_years == 2


def test_preferred_heading_covers_the_lines_below_it():
    facts = analyze_job(JOBS[1]["description"])

    assert {("React",), ("TypeScript",), ("Git",)} <= set(facts.required)
    assert set(facts.preferred) == {("Next.js",), ("Tailwind CSS",)}


def test_years_of_the_company_are_not_a_requirement():
    assert analyze_job("We were founded 12 years ago. Required: Python.").min_years is None


@pytest.mark.parametrize("job", JOBS, ids=[job["name"] for job in JOBS])
def test_strong_medium_and_weak_rank_in_order(job):
    reports = [report_for(job, level) for level in ("strong", "medium", "weak")]
    strong, medium, weak = (report.overall_score for report in reports)

    assert all(report.semantic_status != "unavailable" for report in reports)
    assert strong > medium > weak


def test_every_part_is_explained_and_weights_fill_the_total():
    duty = "\n- Build internal tools for the support team"
    report = report_for({**BACKEND, "description": BACKEND["description"] + duty}, "medium")

    assert report.score_type == "job_match"
    assert {part.key for part in report.components} == {
        "required_skills",
        "preferred_skills",
        "relevant_experience",
        "years",
        "resume_quality",
    }
    assert all(part.explanation for part in report.components)
    assert 99 <= sum(part.weight for part in report.components) <= 101
    expected = sum(part.score * part.weight for part in report.components) / 100
    assert abs(report.overall_score - expected) <= 1


def test_matches_carry_evidence_and_missing_skills_get_advice():
    report = report_for(BACKEND, "medium")

    python = next(skill for skill in report.skills.matched if skill.name == "Python")
    assert python.evidence == "Wrote Python scripts and SQL reports for 2 teams"
    assert "Docker" in {skill.name for skill in report.skills.missing}
    docker = next(item for item in report.recommendations if item.id == "skill:Docker")
    assert docker.priority == "high"
    assert docker.message.startswith("If you have used Docker")


def test_evidence_has_no_contact_details():
    resume = ["Skills", "Python, reach me at someone@example.com or +91 90000 00000"] * 3

    report = analyze(make_docx(resume * 2), "r.docx", "Required: Python. " * 8)

    assert report.skills.matched[0].evidence == "Python, reach me at [email] or [phone]"


def test_job_without_known_skills_scores_quality_only():
    report = analyze(make_docx(["A plain line of text about nothing."] * 10), "r.docx",
                     "We want a friendly florist who loves mornings. " * 3)  # fmt: skip

    assert report.score_type == "resume_quality"
    assert [part.key for part in report.components] == ["resume_quality"]
    assert report.warnings


def test_same_input_gives_the_same_score():
    assert (
        report_for(BACKEND, "strong").overall_score == report_for(BACKEND, "strong").overall_score
    )


@pytest.mark.parametrize(
    "data",
    [{"job_description": "too short"}, {"job_title": "x" * 121}],
    ids=["short-description", "long-title"],
)
def test_api_validates_job_fields(api, data):
    response = api.post("/api/v1/analyses", files={"file": ("r.docx", make_docx())}, data=data)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_api_accepts_a_job(api):
    response = api.post(
        "/api/v1/analyses",
        files={"file": ("r.docx", make_docx())},
        data={"job_description": BACKEND["description"], "job_title": "Backend Developer"},
    )

    assert response.status_code == 201
    assert response.json()["score_type"] == "job_match"
    assert response.json()["job_title"] == "Backend Developer"


def test_a_specific_tool_proves_the_general_skill():
    resume = ["Skills", "PostgreSQL, TypeScript"] * 8

    report = analyze(make_docx(resume), "r.docx", "Required: SQL, JavaScript, Docker. " * 4)

    assert [(skill.name, skill.match_type) for skill in report.skills.matched] == [
        ("JavaScript", "implied"),
        ("SQL", "implied"),
    ]
    assert [skill.name for skill in report.skills.missing] == ["Docker"]


ALTERNATIVES = "Required: Python or Java or Go, and AWS, GCP or Azure."


def test_alternatives_are_one_requirement_each():
    assert analyze_job(ALTERNATIVES).required == [("Python", "Java", "Go"), ("AWS", "GCP", "Azure")]


def test_any_alternative_meets_the_requirement():
    resume = ["Skills", "Java, Azure"] * 16

    report = analyze(make_docx(resume), "r.docx", ALTERNATIVES)

    required = next(part for part in report.components if part.key == "required_skills")
    assert (required.score, required.explanation) == (100, "2 of 2 required skills found")
    assert [skill.name for skill in report.skills.matched] == ["Java", "Azure"]
    assert report.skills.missing == []


def test_a_missing_choice_is_reported_once():
    report = analyze(make_docx(["Skills", "Java, Git"] * 16), "r.docx", (ALTERNATIVES + "\n") * 2)

    assert [skill.name for skill in report.skills.missing] == ["AWS, GCP or Azure"]
    assert "skill:AWS, GCP or Azure" in {item.id for item in report.recommendations}


@pytest.mark.parametrize(
    ("text", "required"),
    [
        ("Django, MySQL or PostgreSQL", [("Django",), ("MySQL", "PostgreSQL")]),
        ("Python or Java, Django or Flask", [("Python", "Java"), ("Django", "Flask")]),
        ("Python or Java, Git and SQL", [("SQL",), ("Git",), ("Python", "Java")]),
        ("Strong Python or Go", [("Python", "Go")]),
        ("You will write Python or Java. Python is required.", [("Python",)]),
        ("We want people who excel or express interest in Linux.", [("Linux",)]),
    ],
)
def test_only_real_choices_are_grouped(text, required):
    assert analyze_job(text).required == required


def test_a_skill_the_job_does_not_need_is_ignored():
    facts = analyze_job("Python is required. No Java experience is needed.")

    assert (facts.required, facts.preferred) == ([("Python",)], [])
    assert facts.requirements == []


def test_a_skill_the_resume_says_was_never_used_is_ignored():
    resume = ["Summary", "I have never used Docker or Kubernetes.", "Skills", "Python"] * 8

    report = analyze(make_docx(resume), "r.docx", "Required: Python, Docker, Kubernetes. " * 3)

    assert report.resume.skills == ["Python"]
    assert [skill.name for skill in report.skills.missing] == ["Docker", "Kubernetes"]


@pytest.mark.parametrize(
    "text",
    [
        "Knowledge of Docker is not required.",
        "Docker experience isn’t necessary",
        "We don't expect you to know Docker",
        "No prior experience with Docker",
        "I haven't worked with Docker yet",
        "Not familiar with Docker",
        "Built the site without using Docker",
        "Never used Docker, Kubernetes or Jenkins",
    ],
)
def test_negated_skills_are_removed(text):
    assert find_skills(affirmed(text)) == []


@pytest.mark.parametrize(
    ("text", "skills"),
    [
        ("Not only Python but also Docker", ["Python", "Docker"]),
        ("Deployed without downtime using Docker", ["Docker"]),
        ("Never used Docker, Python is my main language", ["Python"]),
        ("Never used Docker but run Kubernetes daily", ["Kubernetes"]),
        ("Docker is preferred but not required", ["Docker"]),
        ("Docker is not required, but a plus", ["Docker"]),
        ("Never missed a release of our React app", ["React"]),
        ("Experience with SQL and No SQL databases", ["SQL"]),
    ],
)
def test_other_uses_of_no_and_not_keep_the_skill(text, skills):
    assert find_skills(affirmed(text)) == skills


def test_a_line_about_what_was_never_done_is_not_experience():
    sections = {"experience": "I have never used Docker.\nBuilt the site without using templates"}

    lines = work_lines("", sections)

    assert lines == ["Built the site without using templates"]


def test_ai_notes_do_not_bring_a_negated_skill_back():
    reply = Reply(
        resume_skills=["Docker"],
        required_skills=["Java"],
        preferred_skills=[],
        shown_skills=[],
        summary="",
        suggestions=[],
    )

    ai, _ = check(reply, "I have never used Docker.", "No Java experience is needed.", [], [], [])

    assert (ai.resume_skills, ai.job_skills) == ([], [])


@pytest.mark.parametrize(
    "text",
    ["no Java" + " " * 50_000 + "x", "not " + "Java or " * 6_000],
    ids=["spaces", "long-list"],
)
def test_a_crafted_line_is_read_quickly(text):
    start = time.perf_counter()

    affirmed(text)

    assert time.perf_counter() - start < 5


def names(choices: list[tuple[str, ...]]) -> set[str]:
    return {name for choice in choices for name in choice}


def test_the_company_platform_is_not_required():
    facts = analyze_job("About the company: our platform runs on Kafka, Kubernetes, Scala")

    assert (facts.required, facts.preferred, facts.requirements) == ([], [], [])


def test_a_new_heading_ends_the_preferred_section():
    facts = analyze_job("Nice to have:\n- Kafka\nWhat you will bring:\n- Java\n- PostgreSQL")

    assert names(facts.required) == {"Java", "PostgreSQL"}
    assert names(facts.preferred) == {"Kafka"}


@pytest.mark.parametrize(
    "text",
    [
        "About us\nOur services run on Kafka.\nWhat you will do\n- Write Python",
        "About Acme\nAcme is a Kafka shop.\nThe Role\n- Write Python",
        "What we offer:\n- Docker workshops\n- AWS certification budget\nTech Stack:\n- Python",
        "- Write Python\nBenefits:\n- AWS certification budget",
        "About us: we run Kafka.\nWrite Python daily.",
        "Our product is a React dashboard.\nOur engineering team uses Docker.\nWrite Python.",
    ],
)
def test_skills_that_describe_the_employer_are_left_out(text):
    assert names(analyze_job(text).required) == {"Python"}


@pytest.mark.parametrize(
    "text",
    [
        "About us\nWe build tools for schools.\nWe are looking for a Python developer.",
        "About Us: We are a small startup. You will write Python.",
        "About the role\nWrite Python daily.",
        "About us\nWe build tools.\nHere is our wishlist for the next person to join\n- Python",
        "Maintain our company's Python services.",
        "Our company is hiring Python developers.",
        "Our team uses Scrum and you will write Python.",
        "Improve the company website with Python.",
    ],
)
def test_requirements_that_mention_us_are_kept(text):
    assert "Python" in names(analyze_job(text).required)


def test_a_duty_that_mentions_the_company_is_kept():
    line = "- Maintain our company website and internal tools"

    assert analyze_job(line).requirements == ["Maintain our company website and internal tools"]


def test_the_age_of_the_company_is_not_the_years_wanted():
    text = "About us\nOur founders have 20+ years of experience.\nRequirements:\n- SQL"

    facts = analyze_job(text)

    assert facts.min_years is None


@pytest.mark.parametrize(
    "text",
    [
        "Nice to have:\nKafka\nRedis",
        "Nice to have:\n- Kafka\nExperience with:\n- Redis",
        "Nice to have:\n- Kafka\nAny of the following:\n- Redis",
        "Preferred Kafka skills\n- Redis",
    ],
)
def test_lines_inside_the_preferred_section_stay_preferred(text):
    facts = analyze_job(text)

    assert (facts.required, names(facts.preferred)) == ([], {"Kafka", "Redis"})


@pytest.mark.parametrize(
    "text",
    [
        "Redis is a plus.",
        "Redis would be a big plus.",
        "Redis is an added advantage.",
        "Redis would be helpful.",
        "Redis experience is appreciated.",
        "Exposure to Redis is not required, though it is welcome.",
        "Redis knowledge is not mandatory but would be useful.",
        "Ideally you know Redis.",
        "Preference will be given to people who know Redis.",
        "Nice-to-haves:\n- Redis",
        "Skills that will make you stand out\n- Redis",
        "Added Advantage:\n- Redis",
        "Pluses\n- Redis",
    ],
)
def test_reads_the_ways_of_saying_a_skill_is_optional(text):
    facts = analyze_job(f"Python is required.\n{text}")

    assert (facts.required, facts.preferred) == ([("Python",)], [("Redis",)])


@pytest.mark.parametrize(
    "text",
    [
        "Python is required, Redis is a plus.",
        "Python is essential and Redis will be an asset.",
        "Python experience, preferably with Redis.",
        "You have strong Python and ideally Redis.",
        "- Python (Redis is a plus)",
        "- Redis (preferred), Python",
        "- Python, Redis (good to have)",
        "- Redis (optional)\n- Python",
        "Preferred: Redis.\n- Python",
    ],
)
def test_only_part_of_a_line_is_optional(text):
    facts = analyze_job(text)

    assert (facts.required, facts.preferred) == ([("Python",)], [("Redis",)])


@pytest.mark.parametrize(
    "text",
    [
        "Desired Candidate Profile\n- Python",
        "You will write the bonus service in Python.",
        "You will write a bonus calculation engine in Python.",
        "You will build optional two-factor login in Python.",
        "You will help make our Python tooling even better.",
        "You will give our customers a helpful Python tool.",
        "We are an asset management firm. You will write Python.",
    ],
)
def test_everyday_words_do_not_make_a_skill_optional(text):
    facts = analyze_job(text)

    assert (names(facts.required), facts.preferred) == ({"Python"}, [])


def test_years_before_an_optional_ending_still_count():
    facts = analyze_job("3+ years of experience, ideally with Django.")

    assert (facts.min_years, facts.preferred) == (3, [("Django",)])


@pytest.mark.parametrize(
    "text",
    [
        "about us " * 1_100,
        "About " + "A " * 5_000,
        "what you " * 1_100 + ":",
        "our team " * 1_100,
        "(" * 10_000,
        "(preferred)" * 900,
        "required, " * 1_000 + "a plus",
        "a" + " " * 10_000 + "ideally",
        "a big " * 1_700,
    ],
    ids=["about", "name", "role-heading", "team"]
    + ["open-brackets", "brackets", "required", "gap", "adjectives"],
)
def test_a_crafted_job_line_is_read_quickly(text):
    start = time.perf_counter()

    analyze_job(text)

    assert time.perf_counter() - start < 5


def test_react_native_is_not_read_as_react():
    facts = analyze_job("Requirements:\n- React Native and Node.js")

    assert facts.required == [("React Native",), ("Node.js",)]
    assert not mentions("Built a React Native app", "react")


def test_react_native_work_still_shows_react():
    text = "Built a React Native app for a campus"

    matched, _ = match_skills([("React",)], text, {})

    assert [(match.name, match.match_type) for match in matched] == [("React", "implied")]
