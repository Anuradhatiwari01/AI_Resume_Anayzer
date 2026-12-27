"""What the model may reply, and which parts of a reply are believed.

The resume and job text are untrusted, so the reply is too. Nothing here touches the score.
"""

import re

from pydantic import BaseModel, ConfigDict

from app.extraction.skills import affirmed, find_skills, mentions
from app.jobs import YEARS
from app.llm.redaction import LINK
from app.matching.skills import IMPLIED_BY, evidence_line
from app.schemas import Ai, AiJobSkill, AiShownSkill, Recommendation

MAX_SKILLS = 10
MAX_SKILL_CHARS = 40
MAX_SKILL_WORDS = 4
MAX_SUGGESTIONS = 5
MAX_TEXT_CHARS = 300
MAX_SUMMARY_CHARS = 600
MIN_QUOTE_WORDS = 4
# "2+ years" or "Bachelor's degree" are asked for, but they are not skills.
NOT_A_SKILL = re.compile(r"\b(?:years?|yrs?|experience|degree)\b|^\d", re.IGNORECASE)


class _Strict(BaseModel):
    # The provider's strict mode wants every field required and no others.
    model_config = ConfigDict(extra="forbid")


class ShownSkill(_Strict):
    skill: str
    line: str


class Suggestion(_Strict):
    message: str
    reason: str


class Reply(_Strict):
    resume_skills: list[str]
    required_skills: list[str]
    preferred_skills: list[str]
    shown_skills: list[ShownSkill]
    summary: str
    suggestions: list[Suggestion]


def _clean(text: str) -> str:
    # Postgres cannot store a zero byte.
    return " ".join(text.replace("\x00", "").split())


def _new_skills(names: list[str], source: str, known: list[str]) -> list[str]:
    """Skills that are written in the source and that the rules did not already find."""
    seen = {name.casefold() for name in known}
    found = []
    for name in map(_clean, names):
        if (
            not name
            or len(name) > MAX_SKILL_CHARS
            or len(name.split()) > MAX_SKILL_WORDS
            or NOT_A_SKILL.search(name)
            or name.casefold() in seen
            or not mentions(source, name)
        ):
            continue
        dictionary = find_skills(name, name)
        if dictionary and set(dictionary) <= set(known):
            continue  # the same skill under another name
        seen.add(name.casefold())
        found.append(name)
    return found[:MAX_SKILLS]


def _shown(items: list[ShownSkill], resume: str, missing: list[str]) -> list[AiShownSkill]:
    """Missing skills that a real resume line shows in other words."""

    def plain(line: str) -> str:
        return _clean(line).strip(" •▪●‣◦*-.").casefold()

    wanted = {name.casefold(): name for name in missing}
    lines = [(plain(line), line) for line in resume.splitlines()]
    found: dict[str, str] = {}
    for item in items:
        name = wanted.get(_clean(item.skill).casefold())
        quote = plain(item.line)
        if not name or len(quote.split()) < MIN_QUOTE_WORDS:
            continue
        if line := next((line for text, line in lines if quote in text), None):
            found[name] = evidence_line(line)
    return [AiShownSkill(name=name, evidence=line) for name, line in found.items()]


def _names_a_lacking_skill(text: str, skills: list[str], lacking: list[str]) -> bool:
    return bool(set(find_skills(text)) - set(skills)) or any(mentions(text, n) for n in lacking)


def check(
    reply: Reply,
    resume: str,
    job: str,
    resume_skills: list[str],
    job_skills: list[str],
    missing: list[str],
) -> tuple[Ai, list[Recommendation]]:
    """Keep what the text supports. `resume` and `job` are exactly what was sent."""
    # A skill the text says is not had or not wanted supports nothing.
    resume, job = affirmed(resume), affirmed(job)
    extra = _new_skills(reply.resume_skills, resume, resume_skills)
    required = _new_skills(reply.required_skills, job, job_skills)
    preferred = _new_skills(reply.preferred_skills, job, [*job_skills, *required])
    asked = [
        AiJobSkill(name=name, importance=importance, in_resume=mentions(resume, name))
        for importance, names in (("required", required), ("preferred", preferred))
        for name in names
    ]

    # Never tell someone to claim a skill their resume does not show. A tool also shows
    # the general skill it proves: PostgreSQL shows SQL.
    proved = [name for name, tools in IMPLIED_BY.items() if set(tools) & set(resume_skills)]
    shows = [*resume_skills, *extra, *proved]
    lacking = [*missing, *(skill.name for skill in asked if not skill.in_resume)]
    shown = _shown(reply.shown_skills, resume, missing)

    def safe(text: str, shows: list[str], lacking: list[str]) -> bool:
        return not LINK.search(text) and not _names_a_lacking_skill(text, shows, lacking)

    # The summary describes the resume, so it may name a skill that a line there backs.
    # It is kept whole or not at all: single sentences do not read well on their own.
    backed = [item.name for item in shown]
    summary = _clean(reply.summary)
    if len(summary) > MAX_SUMMARY_CHARS or not safe(
        summary, [*shows, *backed], [name for name in lacking if name not in backed]
    ):
        summary = ""
    advice = []
    for item in reply.suggestions:
        message, reason = _clean(item.message), _clean(item.reason)
        both = f"{message} {reason}"
        if (
            message
            and len(message) <= MAX_TEXT_CHARS
            and len(reason) <= MAX_TEXT_CHARS
            and not YEARS.search(both)
            and safe(both, shows, lacking)
        ):
            advice.append((message, reason or message))

    ai = Ai(
        status="ok",
        summary=summary or None,
        resume_skills=extra,
        job_skills=asked,
        shown_skills=shown,
    )
    return ai, [
        Recommendation(
            id=f"ai:{number}", priority="low", message=message, reason=reason, source="ai"
        )
        for number, (message, reason) in enumerate(advice[:MAX_SUGGESTIONS], start=1)
    ]
