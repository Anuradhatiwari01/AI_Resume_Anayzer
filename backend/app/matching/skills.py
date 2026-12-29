from dataclasses import dataclass
from typing import Literal

from app.extraction.contact import EMAIL, PHONE
from app.extraction.skills import affirmed, find_skills

MAX_EVIDENCE_CHARS = 160

# Using the tool on the right shows the skill on the left.
IMPLIED_BY = {
    "SQL": ["PostgreSQL", "MySQL", "SQLite", "MariaDB"],
    "JavaScript": ["TypeScript"],
    "Python": ["Django", "Flask", "FastAPI"],
    "React": ["Next.js", "React Native"],
    "Vue.js": ["Nuxt.js"],
    "Node.js": ["Express"],
    "CSS": ["Tailwind CSS", "Sass"],
    "Git": ["GitHub", "GitLab", "Bitbucket"],
}


@dataclass
class Match:
    name: str
    match_type: Literal["exact", "alias", "implied"]
    evidence: str


def evidence_line(line: str) -> str:
    """A resume line to show as proof, without contact details."""
    line = PHONE.sub("[phone]", EMAIL.sub("[email]", line)).strip(" •*-")
    if len(line) <= MAX_EVIDENCE_CHARS:
        return line
    return line[: MAX_EVIDENCE_CHARS - 1].rstrip() + "…"


def either(choice: tuple[str, ...]) -> str:
    """A choice as words: "AWS, GCP or Azure"."""
    *first, last = choice
    return f"{', '.join(first)} or {last}" if first else last


def _best(choice: tuple[str, ...], proof: dict[str, str]) -> Match | None:
    """The proof for the first skill of a choice that the resume names, else one it implies."""
    for name in choice:
        if line := proof.get(name):
            match_type = "exact" if name.lower() in line.lower() else "alias"
            return Match(name, match_type, evidence_line(line))
    for name in choice:
        if line := next(filter(None, map(proof.get, IMPLIED_BY.get(name, []))), None):
            return Match(name, "implied", evidence_line(line))
    return None


def match_skills(
    wanted: list[tuple[str, ...]], text: str, sections: dict[str, str]
) -> tuple[list[Match], list[tuple[str, ...]]]:
    """Split the wanted choices into those the resume meets and those it does not."""
    skills_section = sections.get("skills", "")
    skills_lines = set(skills_section.splitlines())
    # Lines that describe work are better proof than a list of skills.
    lines = sorted(text.splitlines(), key=lambda line: line in skills_lines)

    # Later lines first, so that the best proof is the one that stays.
    proof: dict[str, str] = {}
    for line in reversed(lines):
        listed = line if line in skills_lines or line in skills_section else ""
        proof.update(dict.fromkeys(find_skills(affirmed(line), affirmed(listed)), line))

    matched: list[Match] = []
    missing: list[tuple[str, ...]] = []
    for choice in wanted:
        if match := _best(choice, proof):
            matched.append(match)
        else:
            missing.append(choice)
    return matched, missing
