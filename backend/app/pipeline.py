import time
import uuid
from datetime import UTC, date, datetime
from pathlib import PurePath

from app.extraction.education import find_degrees
from app.extraction.experience import experience_years
from app.extraction.sections import split_sections
from app.extraction.skills import affirmed, find_skills
from app.jobs import JobFacts, analyze_job
from app.llm.advisor import Advisor
from app.logs import log_stage
from app.matching.semantic import match_requirements, work_lines
from app.matching.skills import either, match_skills
from app.parsing import clean_text, extract_text
from app.schemas import Ai, MatchedSkill, MissingSkill, Report, ResumeFacts, Skills
from app.scoring.quality import run_checks
from app.scoring.recommendations import recommend
from app.scoring.score import SCORING_VERSION, job_parts, overall, quality_part


def read_resume(text: str, sections: dict[str, str], today: date) -> ResumeFacts:
    return ResumeFacts(
        skills=find_skills(affirmed(text), affirmed(sections.get("skills", ""))),
        experience_years=experience_years(sections.get("experience", ""), today),
        degrees=find_degrees(sections.get("education", "")),
    )


def analyze(
    content: bytes,
    file_name: str,
    job_description: str | None = None,
    job_title: str | None = None,
    advisor: Advisor | None = None,
) -> Report:
    started = time.perf_counter()
    text = extract_text(content, file_name)
    sections = split_sections(text)
    now = datetime.now(UTC)
    facts = read_resume(text, sections, now.date())
    quality, checks = run_checks(text, sections)
    started = log_stage("parse", started)

    job_text = clean_text(job_description or "")
    job = analyze_job(job_text) if job_text else JobFacts()
    required = match_skills(job.required, text, sections)
    preferred = match_skills(job.preferred, text, sections)
    # The model is called now, so that it runs while the lines are compared by meaning.
    review = None
    if advisor:
        review = advisor.start(
            text,
            job_text,
            facts.skills,
            [name for choice in (*job.required, *job.preferred) for name in choice],
            [name for choice in (*required[1], *preferred[1]) for name in choice],
        )

    parts = [quality_part(quality, sum(check.passed for check in checks), len(checks))]
    warnings = []
    # Years alone say too little to call the result a job match.
    is_job_match = bool(job.required or job.preferred)
    semantic_status = "not_used"
    if is_job_match:
        matches = None
        if job.requirements:
            matches = match_requirements(job.requirements, work_lines(text, sections))
            semantic_status = "ok" if matches is not None else "unavailable"
        if semantic_status == "unavailable":
            warnings.append(
                "Matching by meaning was unavailable, so relevant experience is not scored. "
                "Upload again later for the full report."
            )
        parts = job_parts(job, required, preferred, facts.experience_years, matches) + parts
    elif job_description:
        warnings.append(
            "No known skills were found in the job description, so only resume quality is scored."
        )
    score, components = overall(parts)
    started = log_stage("match", started)

    years_short = (
        is_job_match and bool(job.min_years) and ((facts.experience_years or 0) < job.min_years)
    )
    importances = (("required", required), ("preferred", preferred))
    lacking = [[either(choice) for choice in missing] for _, missing in (required, preferred)]
    ai, advice, ai_warnings = review() if review else (Ai(), [], [])
    if review:
        # The call runs during matching, so this is only what the upload still waited.
        log_stage("llm_wait", started)
    return Report(
        id=uuid.uuid4(),
        created_at=now,
        file_name=PurePath(file_name).name[-255:],
        job_title=job_title,
        score_type="job_match" if is_job_match else "resume_quality",
        scoring_version=SCORING_VERSION,
        overall_score=score,
        components=components,
        skills=Skills(
            matched=[
                MatchedSkill(importance=importance, **vars(match))
                for importance, (matched, _) in importances
                for match in matched
            ],
            missing=[
                MissingSkill(name=name, importance=importance)
                for (importance, _), names in zip(importances, lacking, strict=True)
                for name in names
            ],
        ),
        checks=checks,
        recommendations=recommend(*lacking, checks, years_short) + advice,
        warnings=warnings + ai_warnings,
        resume=facts,
        semantic_status=semantic_status,
        ai=ai,
    )
