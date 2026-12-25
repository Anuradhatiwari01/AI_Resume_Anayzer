import re
from datetime import date

MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sept?|oct|nov|dec)[a-z]*\.?"
_POINT = rf"(?:{_MONTH}\s*'?|(?:0?[1-9]|1[0-2])/)?(?:19|20)\d\d"
_NOW = "present|current|now|till date"
RANGE = re.compile(
    rf"(?<![\w/])(?P<start>{_POINT})\s*(?:-|–|—|to)\s*(?P<end>{_POINT}|{_NOW})",
    re.IGNORECASE,
)


def _month_index(point: str, today: date) -> tuple[int, bool]:
    """Months since year 0, and whether the month itself was written."""
    point = point.lower()
    year = re.search(r"(?:19|20)\d\d", point)
    if not year:
        return today.year * 12 + today.month - 1, True
    name = re.match(r"[a-z]{3}", point)
    number = re.match(r"(\d{1,2})/", point)
    month = MONTHS.index(name[0]) if name else int(number[1]) - 1 if number else 0
    return int(year[0]) * 12 + month, bool(name or number)


def experience_years(text: str, today: date) -> float | None:
    """Total years covered by the date ranges in the text, or None if there are none."""
    now = today.year * 12 + today.month - 1
    periods = []
    for match in RANGE.finditer(text):
        start, _ = _month_index(match["start"], today)
        end, has_month = _month_index(match["end"], today)
        # "Jan - Mar" covers three months; "2023 - 2025" covers two years.
        end = min(end + (1 if has_month else 0), now + 1)
        if end > start:
            periods.append((start, end))
    if not periods:
        return None

    months, covered_to = 0, 0
    for start, end in sorted(periods):
        months += max(0, end - max(start, covered_to))
        covered_to = max(covered_to, end)
    return round(months / 12, 1)
