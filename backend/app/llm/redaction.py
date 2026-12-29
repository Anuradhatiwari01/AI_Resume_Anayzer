"""Take personal details out of text before it leaves the server. Best effort."""

import re

from app.extraction.contact import EMAIL, PHONE
from app.extraction.sections import OTHER_HEADING, PATTERNS
from app.extraction.skills import find_skills

# Web addresses, with or without "https://". One-letter labels are left out for "B.Com",
# and endings in capitals for "Socket.IO".
LINK = re.compile(
    r"\b(?:https?://|www\.)\S+"
    r"|(?<![\w@.-])(?:[a-z0-9-]{2,}\.)+(?-i:com|in|io|dev|me|org|net|app|co|ai)(?![\w.-]*\w)(?:/\S*)?",
    re.IGNORECASE,
)
PERSONAL_HEADING = re.compile(
    r"^\s*(?:personal (?:details|information|profile)|references?|declaration)\s*:?\s*$",
    re.IGNORECASE,
)
PERSONAL_LINE = re.compile(
    r"^\W*(?:address|date of birth|d\.?o\.?b\.?|father'?s? name|mother'?s? name|gender|sex"
    r"|marital status|nationality|passport(?: no\.?)?)\s*[:–-]",
    re.IGNORECASE,
)
NOT_A_NAME = {"resume", "curriculum vitae", "cv"}
# Lines before the first heading hold the name, contact details and address.
MAX_HEADER_LINES = 6
# Without any heading, fewer lines are dropped, so that the content survives.
UNMARKED_HEADER_LINES = 3


def _is_heading(line: str) -> bool:
    return any(pattern.match(line) for pattern in PATTERNS.values())


def mask(text: str) -> str:
    """Hide email addresses, phone numbers and links."""

    def link(match: re.Match[str]) -> str:
        # "Asp.net" looks like an address but is a skill.
        return match[0] if find_skills(match[0], match[0]) else "[link]"

    return PHONE.sub("[phone]", LINK.sub(link, EMAIL.sub("[email]", text)))


def _name_words(lines: list[str]) -> list[str]:
    """The person's name, taken from the first lines, or nothing."""
    for line in lines[:5]:
        line = re.sub(r"^\s*name\s*[:–-]\s*", "", line, flags=re.IGNORECASE).strip()
        words = line.split()
        if (
            1 <= len(words) <= 4
            and all(w[0].isupper() and all(c.isalpha() or c in ".'’-" for c in w) for w in words)
            and line.lower() not in NOT_A_NAME
            and not _is_heading(line)
            and not OTHER_HEADING.match(line)
            and not find_skills(line, line)
        ):
            return words
    return []


def redact_resume(text: str) -> str:
    """The resume without its header, personal details and name."""
    lines = [line for line in text.splitlines() if line.strip()]
    name = _name_words(lines)

    heading = next((index for index, line in enumerate(lines) if _is_heading(line)), None)
    header = (
        UNMARKED_HEADER_LINES if heading is None else min(heading, MAX_HEADER_LINES)
    )  # never the heading itself

    kept, personal = [], False
    for line in lines[header:]:
        if PERSONAL_HEADING.match(line):
            personal = True
        elif _is_heading(line):
            personal = False
        if not personal and not PERSONAL_LINE.match(line):
            kept.append(line)

    text = mask("\n".join(kept))
    if name:
        parts = [" ".join(name), *(word for word in name if len(word) > 2)]
        pattern = "|".join(re.escape(part) for part in parts)
        text = re.sub(rf"(?<!\w)(?:{pattern})(?!\w)", "[name]", text, flags=re.IGNORECASE)
    return text
