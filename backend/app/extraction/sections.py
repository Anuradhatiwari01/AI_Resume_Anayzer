import re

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
    "certifications": "certifications?|courses|licenses",
    "achievements": (
        "achievements|awards|honou?rs|positions of responsibility|extracurricular activities"
    ),
}

# A heading is a line on its own, or "Heading: content". A second word such as
# "Skills & Tools" is allowed.
PATTERNS = {
    name: re.compile(
        rf"^\s*(?:{aliases})(?:\s*(?:&|and)\s*\w+)?\s*(?::\s*(?P<rest>.*))?$", re.IGNORECASE
    )
    for name, aliases in HEADINGS.items()
}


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
            if current:
                sections[current].append(line)
    return {name: "\n".join(lines).strip() for name, lines in sections.items()}
