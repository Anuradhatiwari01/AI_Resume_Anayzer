import re
from dataclasses import dataclass, field

from app.extraction.skills import affirmed, find_skills, remove_skills, split_choices

PREFERRED = re.compile(
    r"\b(?:preferred|nice[ -]to[ -]have|good[ -]to[ -]have|bonus|desirable|optional|a plus)\b",
    re.IGNORECASE,
)
REQUIRED = re.compile(
    r"\b(?:required|requirements|must[ -]have|mandatory|qualifications|responsibilities|skills)\b",
    re.IGNORECASE,
)
# "2+ years", "3-5 years" or "2 years of experience". The lower bound counts.
YEARS = re.compile(
    r"(\d{1,2}(?:\.\d)?)\s*(?:\+|(?:-|–|to)\s*\d{1,2}\s*\+?)?\s*(?:years?|yrs?)\b", re.IGNORECASE
)
# Lines about the employer, not about the person wanted.
ABOUT_EMPLOYER = re.compile(
    r"\b(?:we(?: are|'re)(?! (?:looking|seeking|hiring))|we offer|about us|our (?:company|mission)"
    r"|founded|benefits|perks|salary|equal opportunity|apply (?:now|today|here|by|online))\b",
    re.IGNORECASE,
)
# Words left over when a line only asks for skills.
FILLER = set(
    "an and at of in or the to we you is with have need experience work "
    "skills knowledge strong good using required must".split()
)
MAX_REQUIREMENTS = 10


@dataclass
class JobFacts:
    # One entry is one requirement: any skill in it meets it.
    required: list[tuple[str, ...]] = field(default_factory=list)
    preferred: list[tuple[str, ...]] = field(default_factory=list)
    min_years: float | None = None
    requirements: list[str] = field(default_factory=list)


def _requirement(segment: str, is_list_item: bool) -> str | None:
    """The part of a line that describes work to be done, if any.

    Lines that only name skills or ask for years are left out: those have their own score parts.
    """
    label, colon, rest = segment.partition(":")
    if colon and (REQUIRED.search(label) or PREFERRED.search(label)):
        segment = rest.strip()
    if segment.endswith(":") or ABOUT_EMPLOYER.search(segment) or YEARS.search(segment):
        return None
    without_skills = remove_skills(segment)
    if not is_list_item and without_skills == segment:
        # Most likely a heading or a job title.
        if len(segment.split()) <= (3 if segment.endswith(".") else 5):
            return None
    words = re.findall(r"[a-z]\w+", without_skills.lower())
    return segment if len([word for word in words if word not in FILLER]) >= 2 else None


def _is_heading(segment: str) -> bool:
    return segment.endswith(":") or len(segment.split()) <= 4 and "," not in segment


def _narrowest(
    choices: dict[frozenset, tuple[str, ...]], required: list[tuple[str, ...]] = ()
) -> list[tuple[str, ...]]:
    """Drop a choice that a stricter one already asks for: "Python or Java" beside "Python"."""
    return [
        choice
        for names, choice in choices.items()
        if not any(other < names for other in choices)
        and not any(names.issuperset(other) for other in required)
    ]


def analyze_job(text: str) -> JobFacts:
    """Split a job description into required skills, preferred skills and years."""
    required: dict[frozenset, tuple[str, ...]] = {}
    preferred: dict[frozenset, tuple[str, ...]] = {}
    years: list[float] = []
    requirements: dict[str, None] = {}
    under_preferred = False

    # Lines and sentences. A dot inside "Node.js" does not end a sentence.
    for line in re.split(r"\n|(?<=[.;!?])\s+", text):
        segment = line.strip(" •*-\t")
        if not segment:
            continue
        stated = affirmed(segment)
        is_preferred = bool(PREFERRED.search(segment))
        is_required = bool(REQUIRED.search(stated)) and not is_preferred
        if _is_heading(segment) and (is_preferred or is_required):
            under_preferred = is_preferred
        # A label at the start of a line applies to that line only.
        label = segment.split(":", 1)[0] if ":" in segment else ""
        optional = is_preferred or (under_preferred and not REQUIRED.search(label))

        choices, rest = split_choices(stated)
        # Short names such as "Go" count only where the text is clearly a list.
        listed = rest if "," in segment or label else ""
        target = preferred if optional else required
        for choice in [(name,) for name in find_skills(rest, listed)] + choices:
            target.setdefault(frozenset(choice), choice)

        is_list_item = line.lstrip().startswith(("-", "•", "*"))
        if not optional and (wanted := _requirement(stated, is_list_item)):
            requirements[wanted] = None

        if not optional and ("+" in segment or "experience" in segment.lower()):
            years.extend(float(match) for match in YEARS.findall(segment))

    needed = _narrowest(required)
    return JobFacts(
        required=needed,
        preferred=_narrowest(preferred, needed),
        min_years=max(years, default=None),
        requirements=list(requirements)[:MAX_REQUIREMENTS],
    )
