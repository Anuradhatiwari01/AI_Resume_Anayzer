import pytest

from app.extraction.sections import split_sections
from app.scoring.quality import run_checks

CONTACT = ["Test Person", "test@example.com  +91 90000 00000"]


def check(lines: list[str]) -> tuple[int, dict[str, bool]]:
    text = "\n".join([*CONTACT, *lines])
    score, checks = run_checks(text, split_sections(text))
    return score, {item.id: item.passed for item in checks}


def test_filler_resume_scores_low():
    filler = ["very good hard working person"] * 30
    bullets = ["- Good 1", "- Nice 2", "- Great 3"]

    score, _ = check([*filler, *bullets, "Experience", "Education", "Skills"])

    # Only the email, phone and length points are left.
    assert score == 30


def test_short_honest_resume_passes_all_but_length():
    score, passed = check(
        [
            "Experience",
            "Shop Assistant, 2023 - 2025",
            "- Served 80 customers a day",
            "- Recorded 200 samples",
            "- Met monthly targets",
            "Education",
            "B.Com, 2022",
            "Skills",
            "R, C",
        ]
    )

    assert score == 90
    assert not passed["length"]


@pytest.mark.parametrize(
    "bullet",
    [
        "Served 80 customers a day",
        "Served 2000 users every month",
        "Cut response time to 250ms",
        "Reduced reporting errors by 40.",
        "Ranked in the top 10.",
        "Raised ticket closure 30 %",
        "Saved ₹2 lakh a year",
        "Handled 1,00,000 student records",
        "Grew weekly sales 3x",
        "Géré 1.200 clients à Lyon",
        "将页面加载时间缩短了30%",
    ],
)
def test_counts_a_measured_result(bullet):
    _, passed = check([f"- {bullet}"] * 3)

    assert passed["bullets"]
    assert passed["quantified_bullets"]


@pytest.mark.parametrize(
    "bullet",
    [
        "Joined the team in 2023",
        "Worked there during 2023-24 and after",
        "Interned from 06/2024 - present",
        "Gave 24/7 support to users",
        "Built pages with HTML5 and CSS3",
        "Stored files in S3 buckets",
        "Fine-tuned GPT-4 for the chatbot",
        "Rewrote the module in C++17 style",
        "Moved the app to Python 3.11",
        "Did the assigned work 1",
    ],
)
def test_other_digits_are_not_results(bullet):
    _, passed = check([f"- {bullet}"] * 3)

    assert passed["bullets"]
    assert not passed["quantified_bullets"]


@pytest.mark.parametrize("bullet", ["Teamwork", "Good 100%", "- -- ... !!!"])
def test_a_bullet_needs_three_words(bullet):
    _, passed = check([f"- {bullet}"] * 3)

    assert not passed["bullets"]
