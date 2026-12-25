import json
from pathlib import Path

import pytest

from app.jobs import analyze_job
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

    assert set(facts.required) == {"Python", "FastAPI", "SQL", "Docker", "REST APIs"}
    assert set(facts.preferred) == {"AWS", "Redis"}
    assert facts.min_years == 2


def test_preferred_heading_covers_the_lines_below_it():
    facts = analyze_job(JOBS[1]["description"])

    assert {"React", "TypeScript", "Git"} <= set(facts.required)
    assert set(facts.preferred) == {"Next.js", "Tailwind CSS"}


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
