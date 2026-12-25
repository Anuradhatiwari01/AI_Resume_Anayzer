import re

# Upper-case forms such as "B.E." and "MBA" are matched exactly, words in any case.
DEGREES = {
    "Doctorate": r"\bPh\.?\s?D\b|(?i:\bdoctorate\b)",
    "Master's": (r"\bM\.?\s?(?:Tech|Sc|Com|S\b|E\b|A\b)|\bMBA\b|\bMCA\b|(?i:\bmaster(?:'s|s)?\b)"),
    "Bachelor's": (
        r"\bB\.?\s?(?:Tech|Sc|Com|S\b|E\b|A\b)|\bBCA\b|\bBBA\b|(?i:\bbachelor(?:'s|s)?\b)"
    ),
    "Diploma": r"(?i:\bdiploma\b)",
}


def find_degrees(education_section: str) -> list[str]:
    return [level for level, pattern in DEGREES.items() if re.search(pattern, education_section)]
