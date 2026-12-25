from app.jobs import JobFacts
from app.matching.skills import Match
from app.schemas import Component

SCORING_VERSION = "2"

# Relevant experience (25) is added with semantic matching. Parts that do not
# apply are left out and the others are scaled up.
WEIGHTS = {"required_skills": 40, "resume_quality": 15, "preferred_skills": 10, "years": 10}


def _skill_part(
    key: str, label: str, matched: list[Match], missing: list[str], kind: str
) -> Component:
    total = len(matched) + len(missing)
    return Component(
        key=key,
        label=label,
        score=round(100 * len(matched) / total),
        weight=WEIGHTS[key],
        explanation=f"{len(matched)} of {total} {kind} skills found",
        evidence=[f"{match.name}: {match.evidence}" for match in matched],
    )


def quality_part(score: int, passed: int, total: int) -> Component:
    return Component(
        key="resume_quality",
        label="Resume quality",
        score=score,
        weight=WEIGHTS["resume_quality"],
        explanation=f"{passed} of {total} resume checks passed",
        evidence=[],
    )


def job_parts(
    job: JobFacts,
    required: tuple[list[Match], list[str]],
    preferred: tuple[list[Match], list[str]],
    experience_years: float | None,
) -> list[Component]:
    parts = []
    if job.required:
        parts.append(_skill_part("required_skills", "Required skills", *required, "required"))
    if job.preferred:
        parts.append(_skill_part("preferred_skills", "Preferred skills", *preferred, "preferred"))
    if job.min_years:
        found = experience_years or 0
        explanation = (
            f"{found:g} years found, {job.min_years:g} asked for"
            if experience_years is not None
            else f"No dated experience found, {job.min_years:g} years asked for"
        )
        parts.append(
            Component(
                key="years",
                label="Years of experience",
                score=min(100, round(100 * found / job.min_years)),
                weight=WEIGHTS["years"],
                explanation=explanation,
                evidence=[],
            )
        )
    return parts


def overall(parts: list[Component]) -> tuple[int, list[Component]]:
    """Weighted score, with each weight turned into its share of the total."""
    total = sum(part.weight for part in parts)
    score = round(sum(part.score * part.weight for part in parts) / total)
    shares = [
        part.model_copy(update={"weight": round(100 * part.weight / total)}) for part in parts
    ]
    return score, shares
