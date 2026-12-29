import re

from app.extraction.skills import find_skills

HEADINGS = {
    "summary": "summary|professional summary|profile|objective|career objective|about me",
    "experience": (
        "(?:work |professional |relevant |internship )?experiences?|employment(?: history)?"
        "|work history|internships?"
    ),
    "education": (
        "education(?:al qualifications?)?|academics?|academic (?:background|qualifications?)"
    ),
    "skills": (
        "(?:technical |key |core )?skills(?: summary)?|technical proficienc(?:y|ies)"
        "|technologies|tech stack"
    ),
    "projects": "(?:personal |academic |key )?projects",
    "certifications": "certifications?|courses|licenses|trainings?",
    "achievements": (
        "achievements|awards|honou?rs|positions of responsibility|extracurricular activities"
        "|volunteering|leadership experience"
    ),
}


# A heading is a line on its own, or "Heading: content". A second word such as
# "Skills & Tools" is allowed.
def _heading(aliases: str) -> re.Pattern[str]:
    return re.compile(
        rf"^\s*(?:{aliases})(?:\s*(?:&|and)\s*\w+)?\s*(?::\s*(?P<rest>.*))?$", re.IGNORECASE
    )


PATTERNS = {name: _heading(aliases) for name, aliases in HEADINGS.items()}
# Headings of none of these sections. They only end the section above.
OTHER_HEADING = _heading("interests|areas? of interest|languages known")


def split_sections(text: str) -> dict[str, str]:
    """Return the text under each heading found. Text before the first one is left out."""
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in text.splitlines():
        for name, pattern in PATTERNS.items():
            match = pattern.match(line)
            if match:
                current = name
                sections.setdefault(name, [])
                if match["rest"]:
                    sections[name].append(match["rest"])
                break
        else:
            other = OTHER_HEADING.match(line)
            # Cut short, so that a crafted long line stays quick to read.
            rest = (other["rest"] or "")[:200] if other else ""
            # "Languages Known: C, Python" lists skills, so it stays where it is.
            if other and not find_skills(rest, rest):
                current = None
            elif current:
                sections[current].append(line)
    return {name: "\n".join(lines).strip() for name, lines in sections.items()}
