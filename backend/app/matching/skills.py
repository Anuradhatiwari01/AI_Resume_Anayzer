from dataclasses import dataclass
from typing import Literal

from app.extraction.contact import EMAIL, PHONE
from app.extraction.skills import find_skills

MAX_EVIDENCE_CHARS = 160

# Using the tool on the right shows the skill on the left.
IMPLIED_BY = {
    "SQL": ["PostgreSQL", "MySQL", "SQLite"],
    "JavaScript": ["TypeScript"],
    "Python": ["Django", "Flask", "FastAPI"],
    "React": ["Next.js"],
    "Node.js": ["Express"],
    "CSS": ["Tailwind CSS", "Sass"],
    "Git": ["GitHub", "GitLab"],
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


def match_skills(
    wanted: list[str], text: str, sections: dict[str, str]
) -> tuple[list[Match], list[str]]:
    """Split the wanted skills into those the resume shows and those it does not."""
    skills_section = sections.get("skills", "")
    skills_lines = set(skills_section.splitlines())
    # Lines that describe work are better proof than a list of skills.
    lines = sorted(text.splitlines(), key=lambda line: line in skills_lines)

    # Later lines first, so that the best proof is the one that stays.
    proof: dict[str, str] = {}
    for line in reversed(lines):
        listed = line if line in skills_lines or line in skills_section else ""
        proof.update(dict.fromkeys(find_skills(line, listed), line))

    matched: list[Match] = []
    missing: list[str] = []
    for name in wanted:
        if line := proof.get(name):
            match_type = "exact" if name.lower() in line.lower() else "alias"
            matched.append(Match(name, match_type, evidence_line(line)))
        elif line := next(filter(None, map(proof.get, IMPLIED_BY.get(name, []))), None):
            matched.append(Match(name, "implied", evidence_line(line)))
        else:
            missing.append(name)
    return matched, missing
