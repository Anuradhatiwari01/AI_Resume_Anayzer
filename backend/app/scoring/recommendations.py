from app.schemas import Check, Recommendation

# Why each failed check matters.
CHECK_REASONS = {
    "email": "Recruiters need a way to reply.",
    "phone": "Recruiters often call to arrange interviews.",
    "experience_section": "Screening tools and readers look for this heading.",
    "education_section": "Screening tools and readers look for this heading.",
    "skills_section": "A skills list is the quickest way to show what you know.",
    "bullets": "Short points are easier to scan than paragraphs.",
    "quantified_bullets": "Numbers show the size of your results.",
    "length": "Too little says nothing; too much is not read.",
}
HIGH_PRIORITY_CHECKS = {"email", "phone", "experience_section"}
ORDER = {"high": 0, "medium": 1, "low": 2}


def recommend(
    missing_required: list[str],
    missing_preferred: list[str],
    checks: list[Check],
    years_short: bool,
) -> list[Recommendation]:
    items: list[tuple[str, str, str, str]] = []
    for skills, priority, kind in (
        (missing_required, "high", "requires"),
        (missing_preferred, "low", "prefers"),
    ):
        items.extend(
            (
                f"skill:{skill}",
                priority,
                f"If you have used {skill}, show where, with an example.",
                f"The job {kind} {skill} and it was not found in your resume.",
            )
            for skill in skills
        )
    if years_short:
        items.append(
            (
                "years",
                "medium",
                "List all relevant work, including internships, with start and end months.",
                "The job asks for more experience than could be counted from your dates.",
            )
        )
    items.extend(
        (
            check.id,
            "high" if check.id in HIGH_PRIORITY_CHECKS else "medium",
            check.message,
            CHECK_REASONS[check.id],
        )
        for check in checks
        if not check.passed
    )
    return [
        Recommendation(id=item_id, priority=priority, message=message, reason=reason, source="rule")
        for item_id, priority, message, reason in sorted(items, key=lambda item: ORDER[item[1]])
    ]
