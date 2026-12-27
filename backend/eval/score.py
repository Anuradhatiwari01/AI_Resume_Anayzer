"""Compare what the app reads from the labelled cases with the labels."""

import json
from collections import Counter
from datetime import date
from functools import cache
from pathlib import Path

from app.extraction.sections import split_sections
from app.extraction.skills import SKILLS_FILE
from app.jobs import analyze_job
from app.parsing import clean_text
from app.pipeline import read_resume

EVAL_DIR = Path(__file__).parent
BASELINE = EVAL_DIR / "baseline.json"
SPLITS = ("tune", "held_out")
# Fixed, so that "Present" gives the same years on every run.
TODAY = date(2026, 12, 1)
RESUME_YEARS_TOLERANCE = 0.1  # about one month


def load(split: str) -> dict:
    return json.loads((EVAL_DIR / f"{split}.json").read_text(encoding="utf-8"))


@cache
def _official_names() -> dict[str, str]:
    skills = json.loads(SKILLS_FILE.read_text(encoding="utf-8"))
    return {
        term.casefold(): name.casefold()
        for name, aliases in skills.items()
        for term in (name, *aliases)
    }


def skill_set(skills: list[str]) -> Counter:
    """Skill names in one form: "Postgres | B" equals "b | PostgreSQL" (either will do)."""
    names = _official_names()
    groups = ([part.strip().casefold() for part in skill.split("|")] for skill in skills)
    return Counter(" | ".join(sorted(names.get(part, part) for part in group)) for group in groups)


def labelled_sections(lines: list[str], headings: dict[str, str | None]) -> Counter:
    """(section, line) for every line under a labelled heading. None means another section."""
    found: Counter = Counter()
    current = None
    for line in lines:
        head, _, rest = line.partition(":")
        if head.strip() in headings or line in headings:
            current = headings[line if line in headings else head.strip()]
            line = "" if line in headings else rest.strip()
        if current and line:
            found[current, line] += 1
    return found


def read_sections(sections: dict[str, str]) -> Counter:
    return Counter(
        (name, line.strip())
        for name, body in sections.items()
        for line in body.splitlines()
        if line.strip()
    )


def evaluate(data: dict) -> tuple[dict[str, float], list[str]]:
    """Percentages for one split, and a line for every mistake."""
    right: Counter = Counter()
    found: Counter = Counter()
    expected: Counter = Counter()
    mistakes: list[str] = []

    def compare(measure: str, case: str, labels: Counter, read: Counter) -> None:
        right[measure] += (labels & read).total()
        found[measure] += read.total()
        expected[measure] += labels.total()
        for kind, items in (("missed", labels - read), ("wrongly read", read - labels)):
            if items:
                mistakes.append(f"{case}: {measure} {kind}: {sorted(items.elements())}")

    def check_years(
        measure: str, case: str, label: float | None, read: float | None, tolerance: float
    ) -> None:
        if label is None or read is None:
            correct = label is read
        else:
            correct = abs(label - read) <= tolerance + 1e-9
        right[measure] += correct
        expected[measure] += 1
        if not correct:
            mistakes.append(f"{case}: {measure} should be {label}, read {read}")

    for case in data["jobs"]:
        job = analyze_job(clean_text("\n".join(case["text"])))
        name = case["name"]
        for measure, labels, choices in (
            ("required skills", case["required"], job.required),
            ("preferred skills", case["preferred"], job.preferred),
        ):
            compare(measure, name, skill_set(labels), skill_set([" | ".join(c) for c in choices]))
        check_years("job years", name, case["min_years"], job.min_years, 0)

    for case in data["resumes"]:
        text = clean_text("\n".join(case["text"]))
        sections = split_sections(text)
        lines = [line.strip() for line in text.splitlines()]
        name = case["name"]
        compare(
            "resume sections",
            name,
            labelled_sections(lines, case["headings"]),
            read_sections(sections),
        )
        facts = read_resume(text, sections, TODAY)
        compare("resume skills", name, skill_set(case["skills"]), skill_set(facts.skills))
        check_years(
            "resume years",
            name,
            case["experience_years"],
            facts.experience_years,
            RESUME_YEARS_TOLERANCE,
        )

    def percent(part: int, whole: int) -> float:
        return round(100 * part / whole, 1) if whole else 0.0

    results = {}
    for measure in ("required skills", "preferred skills", "resume skills", "resume sections"):
        results[f"{measure} precision"] = percent(right[measure], found[measure])
        results[f"{measure} recall"] = percent(right[measure], expected[measure])
    for measure in ("job years", "resume years"):
        results[f"{measure} right"] = percent(right[measure], expected[measure])
    return results, mistakes


def table(results: dict[str, dict[str, float]]) -> str:
    """A markdown table, also pasted into docs/TESTING_STRATEGY.md."""
    rows = ["| Measure (%) | Tune | Held out |", "|---|---|---|"]
    for measure in results["tune"]:
        values = " | ".join(f"{results[split][measure]:.1f}" for split in SPLITS)
        rows.append(f"| {measure.capitalize()} | {values} |")
    return "\n".join(rows)


def drops(results: dict[str, dict[str, float]], baseline: dict[str, dict[str, float]]) -> list[str]:
    """Every number that is now below the recorded one."""
    return [
        f"{split}: {measure} fell from {recorded} to {results[split][measure]}"
        for split, measures in baseline.items()
        for measure, recorded in measures.items()
        if results[split][measure] < recorded
    ]
