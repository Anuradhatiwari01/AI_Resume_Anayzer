import json
from pathlib import Path

import numpy as np
import pytest

from app.jobs import analyze_job
from app.matching import semantic
from app.pipeline import analyze
from tests.files import make_docx

PAIRS = json.loads((Path(__file__).parent / "semantic_pairs.json").read_text(encoding="utf-8"))

JOB = """Backend Developer
About us:
We are a small team that builds tools for schools.
Responsibilities:
- Build web services that mobile apps talk to
- Cut the time our pages take to load
- 2+ years of experience
Nice to have:
- Mentor junior developers
Required: Python.
"""
PARAPHRASED = [
    "Experience",
    "- Developed HTTP endpoints used by our iOS and Android clients",
    "- Made the website open three times faster for visitors",
]
UNRELATED = [
    "Experience",
    "- Organised the college cultural festival for 500 people",
    "- Sold insurance plans to walk-in customers every day",
]


def report_for(lines: list[str]):
    return analyze(make_docx([*lines, "Skills", "Python"] * 3), "r.docx", JOB)


def part(report, key: str):
    return next((item for item in report.components if item.key == key), None)


@pytest.fixture
def no_model(monkeypatch):
    def fail():
        raise OSError("model not downloaded")

    monkeypatch.setattr(semantic, "_failed", False)  # restored after the test
    monkeypatch.setattr(semantic, "load_model", fail)
    return monkeypatch


def matched(pairs: list[list[str]]) -> list[list[str]]:
    return [pair for pair in pairs if semantic.match_requirements(pair[:1], pair[1:])[0][1]]


def test_unrelated_pairs_do_not_match():
    assert matched(PAIRS["tune"]["unrelated"]) == []
    # Known limit: "accounts" has two meanings. The cut-off is not tuned on these pairs.
    assert matched(PAIRS["held_out"]["unrelated"]) == [
        [
            "Manage relationships with key accounts",
            "Added user accounts and roles to an admin panel",
        ]
    ]


@pytest.mark.parametrize("split", ["tune", "held_out"])
def test_most_paraphrased_pairs_match(split):
    # The two groups overlap slightly, so the cut-off gives up the weakest matches.
    assert len(matched(PAIRS[split]["match"])) >= 0.75 * len(PAIRS[split]["match"])


def test_requirements_leave_out_headings_employer_years_and_optional_lines():
    assert analyze_job(JOB).requirements == [
        "Build web services that mobile apps talk to",
        "Cut the time our pages take to load",
    ]


@pytest.mark.parametrize(
    "line",
    [
        "- Apply statistical methods to sales data",
        "We are looking for a developer who can build payment services.",
    ],
)
def test_lines_that_only_look_like_employer_text_are_kept(line):
    assert len(analyze_job(line).requirements) == 1


def test_requirement_labels_are_removed_and_the_number_is_limited():
    many = "\n".join(f"- Maintain the billing service number {n}" for n in range(30))

    assert analyze_job("Required: keep Linux servers patched.").requirements == [
        "keep Linux servers patched."
    ]
    assert len(analyze_job(many).requirements) == 10


@pytest.mark.parametrize(
    "line",
    [
        "Required: Python, Docker.",
        "- Strong React and TypeScript",
        "You have 2+ years of experience building services.",
        "DevOps Engineer.",
    ],
)
def test_skill_lists_years_and_titles_are_not_requirements(line):
    assert analyze_job(line).requirements == []


def test_work_lines_take_bullets_first():
    experience = "\n".join(
        ["Software Engineer, Example Labs, 2023"]
        + [f"• Fixed bug number {n} in the app" for n in range(2)]
    )

    lines = semantic.work_lines(experience, {"experience": experience})

    assert lines == [
        "Fixed bug number 0 in the app",
        "Fixed bug number 1 in the app",
        "Software Engineer, Example Labs, 2023",
    ]


def test_at_most_thirty_short_lines_reach_the_model(monkeypatch):
    sent = []

    def embed(texts):
        sent.extend(texts)
        return np.ones((len(texts), 1))

    monkeypatch.setattr(semantic, "_embed", embed)
    semantic.match_requirements(["job " * 100] * 10, ["resume " * 100] * 50)

    assert len(sent) == 30
    assert max(map(len, sent)) == 200


def test_work_lines_without_headings_skip_contact_details_and_skills():
    text = "Mail me at someone@example.com any time\nBuilt a library catalogue for my school\nShort"
    skills = "Python, Java, HTML, CSS"

    lines = semantic.work_lines(f"{text}\n{skills}", {"skills": skills})

    assert lines == ["Built a library catalogue for my school"]


def test_paraphrased_experience_counts_and_unrelated_does_not():
    paraphrased, unrelated = report_for(PARAPHRASED), report_for(UNRELATED)

    assert part(paraphrased, "relevant_experience").score == 100
    assert part(unrelated, "relevant_experience").score == 0
    assert paraphrased.overall_score > unrelated.overall_score
    assert part(paraphrased, "relevant_experience").evidence[0] == (
        "Build web services that mobile apps talk to → "
        "Developed HTTP endpoints used by our iOS and Android clients"
    )


def test_resume_quality_only_report_does_not_use_the_model(no_model):
    report = analyze(make_docx(), "r.docx")

    assert report.semantic_status == "not_used"
    assert report.warnings == []


def test_report_without_the_model_says_so_and_scales_the_other_parts(no_model):
    report = report_for(PARAPHRASED)

    assert report.semantic_status == "unavailable"
    assert semantic.model_status() == "unavailable"
    assert part(report, "relevant_experience") is None
    assert not any("Build web services" in item for c in report.components for item in c.evidence)
    assert "Matching by meaning was unavailable" in report.warnings[0]
    assert 99 <= sum(item.weight for item in report.components) <= 101


def test_report_made_without_the_model_is_not_reused(api, no_model):
    def upload():
        return api.post(
            "/api/v1/analyses",
            files={"file": ("r.docx", content)},
            data={"job_description": JOB},
        )

    content = make_docx([*PARAPHRASED, "Skills", "Python"] * 3)
    degraded = upload()
    no_model.undo()
    complete, again = upload(), upload()

    assert [degraded.status_code, complete.status_code, again.status_code] == [201, 201, 200]
    assert complete.json()["semantic_status"] == "ok"
    assert complete.json()["id"] == degraded.json()["id"] == again.json()["id"]
    assert api.get(f"/api/v1/analyses/{complete.json()['id']}").json() == complete.json()
    assert len(api.get("/api/v1/analyses").json()) == 1
