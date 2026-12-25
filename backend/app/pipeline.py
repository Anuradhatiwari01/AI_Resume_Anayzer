import uuid
from datetime import UTC, date, datetime
from pathlib import PurePath

from app.extraction.education import find_degrees
from app.extraction.experience import experience_years
from app.extraction.sections import split_sections
from app.extraction.skills import find_skills
from app.parsing import extract_text
from app.schemas import Report, ResumeFacts
from app.scoring.quality import SCORING_VERSION, run_checks


def read_resume(text: str, sections: dict[str, str], today: date) -> ResumeFacts:
    return ResumeFacts(
        skills=find_skills(text, sections.get("skills", "")),
        experience_years=experience_years(sections.get("experience", ""), today),
        degrees=find_degrees(sections.get("education", "")),
    )


def analyze(content: bytes, file_name: str) -> Report:
    text = extract_text(content, file_name)
    sections = split_sections(text)
    score, checks = run_checks(text, sections)
    now = datetime.now(UTC)
    return Report(
        id=uuid.uuid4(),
        created_at=now,
        file_name=PurePath(file_name).name[-255:],
        score_type="resume_quality",
        scoring_version=SCORING_VERSION,
        overall_score=score,
        checks=checks,
        resume=read_resume(text, sections, now.date()),
    )
