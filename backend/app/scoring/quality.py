import re

from app.extraction.contact import EMAIL, PHONE
from app.schemas import Check

BULLET = re.compile(r"^\s*(?:[•▪●‣◦*]|-\s)\s*(.+)$", re.MULTILINE)

MIN_WORDS = 150
MAX_WORDS = 1200
MIN_QUANTIFIED_SHARE = 0.3
MIN_BULLET_WORDS = 3

# Chinese and Japanese are written without spaces, so each character is counted as a word.
UNSPACED = re.compile(r"([\u3040-\u30ff\u4e00-\u9fff])")
# Digits that measure nothing: years and "24/7". "2000 users" is a count, not a year.
NOT_A_RESULT = re.compile(
    r"(?<![\w.,$€£₹])(?:19|20)\d\d(?:[-–/]\d\d)?(?![\d%+]|[.,]\d|\s+[a-z]{3,}(?<!s)s\b)"
    r"|(?<!\d)24\s?[/x]\s?7(?!\d)",
    re.IGNORECASE,
)
RESULT = re.compile(
    r"[$€£₹]\s?\d|\d\s?%"  # money or a share
    r"|\b(?:by|to|of|than|over|under|top)[\s-]+~?\d"  # "reduced by 40", "top 10"
    # A count such as "4 teams" or "250 ms", not the digit in "S3", "GPT-4" or "C++17".
    r"|(?<![A-Za-z\d.,+])(?<![A-Za-z]-)\d[\d.,]*\+?\s*[^\W\d_]",
    re.IGNORECASE,
)


def _long_enough(bullet: str) -> bool:
    words = UNSPACED.sub(r" \1 ", bullet).split()
    return sum(any(map(str.isalnum, word)) for word in words) >= MIN_BULLET_WORDS


def run_checks(text: str, sections: dict[str, str]) -> tuple[int, list[Check]]:
    """Return the resume quality score (0 to 100) and the checks behind it."""
    bullets = [bullet for bullet in BULLET.findall(text) if _long_enough(bullet)]
    quantified = sum(1 for bullet in bullets if RESULT.search(NOT_A_RESULT.sub(" ", bullet)))
    words = len(text.split())
    # A heading with nothing under it is not a section.
    filled = {name for name, body in sections.items() if any(map(str.isalpha, body))}

    # (id, points, passed, message when passed, message when failed)
    rules = [
        ("email", 10, bool(EMAIL.search(text)), "Email address found.", "Add an email address."),
        ("phone", 10, bool(PHONE.search(text)), "Phone number found.", "Add a phone number."),
        (
            "experience_section",
            15,
            "experience" in filled,
            "Experience section found.",
            "Add a section headed 'Experience' with your work under it.",
        ),
        (
            "education_section",
            10,
            "education" in filled,
            "Education section found.",
            "Add a section headed 'Education' with your studies under it.",
        ),
        (
            "skills_section",
            15,
            "skills" in filled,
            "Skills section found.",
            "Add a section headed 'Skills' with your skills under it.",
        ),
        (
            "bullets",
            10,
            len(bullets) >= 3,
            "Work is described in bullet points.",
            f"Describe your work in 3 or more bullet points of at least {MIN_BULLET_WORDS} words.",
        ),
        (
            "quantified_bullets",
            20,
            bool(bullets) and quantified / len(bullets) >= MIN_QUANTIFIED_SHARE,
            f"{quantified} of {len(bullets)} bullet points include a measured result.",
            f"Only {quantified} of {len(bullets)} bullet points include a measured result. "
            "Add real numbers, such as time saved or users served.",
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
