import re

from app.extraction.contact import EMAIL, PHONE
from app.schemas import Check

SCORING_VERSION = "1"

BULLET = re.compile(r"^\s*(?:[•▪●‣◦*]|-\s)\s*(.+)$", re.MULTILINE)

MIN_WORDS = 150
MAX_WORDS = 1200
MIN_QUANTIFIED_SHARE = 0.3


def run_checks(text: str, sections: dict[str, str]) -> tuple[int, list[Check]]:
    """Return the resume quality score (0 to 100) and the checks behind it."""
    bullets = BULLET.findall(text)
    quantified = sum(1 for bullet in bullets if re.search(r"\d", bullet))
    words = len(text.split())

    # (id, points, passed, message when passed, message when failed)
    rules = [
        ("email", 10, bool(EMAIL.search(text)), "Email address found.", "Add an email address."),
        ("phone", 10, bool(PHONE.search(text)), "Phone number found.", "Add a phone number."),
        (
            "experience_section",
            15,
            "experience" in sections,
            "Experience section found.",
            "Add a section headed 'Experience'.",
        ),
        (
            "education_section",
            10,
            "education" in sections,
            "Education section found.",
            "Add a section headed 'Education'.",
        ),
        (
            "skills_section",
            15,
            "skills" in sections,
            "Skills section found.",
            "Add a section headed 'Skills'.",
        ),
        (
            "bullets",
            10,
            len(bullets) >= 3,
            "Work is described in bullet points.",
            "Describe your work in short bullet points.",
        ),
        (
            "quantified_bullets",
            20,
            bool(bullets) and quantified / len(bullets) >= MIN_QUANTIFIED_SHARE,
            f"{quantified} of {len(bullets)} bullet points include a number.",
            f"Only {quantified} of {len(bullets)} bullet points include a number. "
            "Add real results, such as time saved or users served.",
        ),
        (
            "length",
            10,
            MIN_WORDS <= words <= MAX_WORDS,
            f"Length is reasonable ({words} words).",
            f"The resume has {words} words. Aim for {MIN_WORDS} to {MAX_WORDS}.",
        ),
    ]

    score = sum(points for _, points, passed, _, _ in rules if passed)
    checks = [
        Check(id=check_id, passed=passed, message=ok if passed else failed)
        for check_id, _, passed, ok, failed in rules
    ]
    return score, checks
