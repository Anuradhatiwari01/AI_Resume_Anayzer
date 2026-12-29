import re
from datetime import date

MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sept?|oct|nov|dec)[a-z]*\.?"
# Full or shortened, and nothing longer: "Marketing - Jun 2025" must not start in March.
_MONTH_NAME = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
    r"|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?"
)
_DAY = r"(?:(?:0?[1-9]|[12]\d|3[01])(?:st|nd|rd|th)?\s+)?"
_POINT = rf"(?:{_DAY}{_MONTH}\s*['’]?|(?:0?[1-9]|1[0-2])/)?(?:19|20)\d\d"
_NOW = "present|current|now|till date"
_TO = r"\s*(?:-|–|—|to)\s*"
RANGE = re.compile(
    rf"(?<![\w/])(?P<start>{_POINT}){_TO}(?P<end>{_POINT}|{_NOW})",
    re.IGNORECASE,
)
# Short forms, written out in full before the ranges are read.
# "Jan'23"
SHORT_YEAR = re.compile(
    rf"(?<![\w/])(?P<month>{_MONTH})\s*['’]\s*(?P<year>\d\d)(?!\d)", re.IGNORECASE
)
# "May - Jul 2025"
SHARED_YEAR = re.compile(
    rf"(?<![\w/])(?P<first>{_MONTH_NAME})(?P<to>{_TO})"
    rf"(?={_DAY}(?P<second>{_MONTH_NAME})\s*(?P<year>(?:19|20)\d\d))",
    re.IGNORECASE,
)
# "2023 - 25". Nothing but punctuation may follow, so that "2000 - 10 ms" is left alone.
SHORT_END = re.compile(
    r"(?<![\w/.$₹])(?P<start>(?:19|20)\d\d)(?P<dash>\s*[-–—]\s*)(?P<end>\d\d)"
    r"(?=[ \t]*(?:$|\.(?!\d)|[,;|()\]•·]|[-–—]\s))",
    re.MULTILINE,
)


def _month(name: str) -> int:
    return MONTHS.index(re.search("|".join(MONTHS), name.lower())[0])


def _short_year(match: re.Match[str]) -> str:
    year = int(match["year"])
    return f"{match['month']} {year + (1900 if year > 50 else 2000)}"


def _shared_year(match: re.Match[str]) -> str:
    # "Dec - Feb 2026" starts in 2025.
    year = int(match["year"]) - (_month(match["first"]) > _month(match["second"]))
    return f"{match['first']} {year}{match['to']}"


def _short_end(match: re.Match[str]) -> str:
    start = int(match["start"])
    end = start - start % 100 + int(match["end"])
    # A job of more than ten years is not written this way; "2000 - 80" is not one.
    if not 0 < end - start <= 10:
        return match[0]
    return f"{start}{match['dash']}{end}"


def _write_out(text: str) -> str:
    text = SHORT_YEAR.sub(_short_year, text)
    text = SHARED_YEAR.sub(_shared_year, text)
    return SHORT_END.sub(_short_end, text)


def _month_index(point: str, today: date) -> tuple[int, bool]:
    """Months since year 0, and whether the month itself was written."""
    point = point.lower()
    year = re.search(r"(?:19|20)\d\d", point)
    if not year:
        return today.year * 12 + today.month - 1, True
    name = re.search("|".join(MONTHS), point)
    number = re.match(r"(\d{1,2})/", point)
    month = MONTHS.index(name[0]) if name else int(number[1]) - 1 if number else 0
    return int(year[0]) * 12 + month, bool(name or number)


def experience_years(text: str, today: date) -> float | None:
    """Total years covered by the date ranges in the text, or None if there are none."""
    now = today.year * 12 + today.month - 1
    periods = []
    for match in RANGE.finditer(_write_out(text)):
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
