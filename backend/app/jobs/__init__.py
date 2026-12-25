import re
from dataclasses import dataclass, field

from app.extraction.skills import find_skills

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


@dataclass
class JobFacts:
    required: list[str] = field(default_factory=list)
    preferred: list[str] = field(default_factory=list)
    min_years: float | None = None


def _is_heading(segment: str) -> bool:
    return segment.endswith(":") or len(segment.split()) <= 4 and "," not in segment


def analyze_job(text: str) -> JobFacts:
    """Split a job description into required skills, preferred skills and years."""
    required: dict[str, None] = {}
    preferred: dict[str, None] = {}
    years: list[float] = []
    under_preferred = False

    # Lines and sentences. A dot inside "Node.js" does not end a sentence.
    for segment in (s.strip(" •*-\t") for s in re.split(r"\n|(?<=[.;!?])\s+", text)):
        if not segment:
            continue
        is_preferred = bool(PREFERRED.search(segment))
        is_required = bool(REQUIRED.search(segment)) and not is_preferred
        if _is_heading(segment) and (is_preferred or is_required):
            under_preferred = is_preferred
        # A label at the start of a line applies to that line only.
        label = segment.split(":", 1)[0] if ":" in segment else ""
        optional = is_preferred or (under_preferred and not REQUIRED.search(label))

        # Short names such as "Go" count only where the text is clearly a list.
        listed = segment if "," in segment or label else ""
        target = preferred if optional else required
        target.update(dict.fromkeys(find_skills(segment, listed)))

        if not optional and ("+" in segment or "experience" in segment.lower()):
            years.extend(float(match) for match in YEARS.findall(segment))

    return JobFacts(
        required=list(required),
        preferred=[skill for skill in preferred if skill not in required],
        min_years=max(years, default=None),
    )
