import json
import re
from collections.abc import Iterator
from functools import cache
from pathlib import Path

SKILLS_FILE = Path(__file__).resolve().parents[1] / "data" / "skills.json"

# Also ordinary English words or single letters. These count only inside a skills
# section, written exactly like this.
AMBIGUOUS = {
    "Go", "R", "C", "Rust", "Swift", "Spring", "Express", "Excel", "Node", "Rails",
    "Communication", "Leadership",
}  # fmt: skip
# In "Django, MySQL or PostgreSQL" only the two databases are a choice. A comma list joins
# an "or" only as far back as its skills are of one kind.
KINDS = [
    {
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust", "Ruby", "PHP",
        "Kotlin", "Swift", "Scala", "R", "C", "Dart", "MATLAB",
    },
    {"React", "Angular", "Vue.js", "Next.js"},
    {
        "Node.js", "Express", "Django", "Flask", "FastAPI", "Spring", "Ruby on Rails", "Laravel",
        ".NET",
    },
    {
        "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "Elasticsearch", "Oracle",
        "DynamoDB", "Cassandra", "Snowflake",
    },
    {"AWS", "Azure", "GCP"},
    {"TensorFlow", "PyTorch", "Keras"},
    {"Jest", "JUnit", "pytest"},
    {"Selenium", "Cypress", "Playwright"},
    {"Kafka", "RabbitMQ"},
    {"Power BI", "Tableau", "Excel"},
]  # fmt: skip


def _bounded(pattern: str) -> str:
    # Not \b: it would find "C" inside "C++" and "C#".
    return rf"(?<![\w+#.])(?:{pattern})(?![\w+#]|\.\w)"


def _pattern(term: str, flags: int) -> re.Pattern[str]:
    return re.compile(_bounded(re.escape(term)), flags)


@cache
def _skills() -> dict[str, list[str]]:
    return json.loads(SKILLS_FILE.read_text(encoding="utf-8"))


@cache
def _dictionary() -> list[tuple[str, list[re.Pattern[str]], list[re.Pattern[str]]]]:
    """(name, patterns valid anywhere, patterns valid only in a skills section)."""
    entries = []
    for name, aliases in _skills().items():
        anywhere, strict = [], []
        for term in [name, *aliases]:
            if term in AMBIGUOUS:
                strict.append(_pattern(term, 0))
            else:
                anywhere.append(_pattern(term, re.IGNORECASE))
        entries.append((name, anywhere, strict))
    return entries


def find_skills(text: str, skills_section: str = "") -> list[str]:
    """Return the dictionary skills named in the text, in dictionary order."""
    return [
        name
        for name, anywhere, strict in _dictionary()
        if any(p.search(text) for p in anywhere) or any(p.search(skills_section) for p in strict)
    ]


def mentions(text: str, term: str) -> bool:
    """Whether the term is written in the text as a whole word, in any case."""
    return bool(_pattern(term, re.IGNORECASE).search(text))


def remove_skills(text: str) -> str:
    """The text without the names of dictionary skills."""
    for _, anywhere, strict in _dictionary():
        for pattern in (*anywhere, *strict):
            text = pattern.sub(" ", text)
    return text


# How skills in a list are joined.
COMMA = re.compile(r"\s*,\s*")
AND_OR = re.compile(r"(?:\s*,?\s*\b(?:and/or|or|nor)\b|\s+and\b|\s*/)\s*", re.IGNORECASE)
EITHER = re.compile(r"(?:\s*,)?\s*\b(?:and/or|or)\b\s+(?:(?:a|an|the)\s+)?", re.IGNORECASE)

# What says a skill is not had or not wanted. Each pattern is tried only beside a skill
# list, so that a very long line stays quick to read.
NOUN = r"(?:experience|knowledge|exposure)"
NEEDED = r"(?:required|needed|necessary|expected|mandatory)"
FILLER = r"(?:(?:any|prior|previous|professional|hands-on|the|a|an)\s+){0,4}"
CUE = re.compile(r"\b(?:no|not|never|without|unfamiliar)\b|n[’']t\b", re.IGNORECASE)
# "never used X"
NOT_HAD_BEFORE = re.compile(
    r"\b(?:never\s+(?:used|worked\s+(?:with|in|on)|written|coded\s+in|learned|learnt|tried)"
    r"|(?:not|[a-z]+n[’']t)\s+(?:yet\s+)?(?:used|worked\s+(?:with|in|on)|learned|learnt)"
    r"|(?:not\s+familiar|unfamiliar)\s+with"
    rf"|(?:no|without)\s+{FILLER}{NOUN}\s+(?:with|in|of|to|using)"
    r"|without\s+using"
    r"|(?:do\s+not|does\s+not|don[’']t|doesn[’']t)\s+(?:need|require|expect)"
    r"(?:\s+you)?(?:\s+to\s+(?:know|learn|have\s+used))?"
    rf")\s+{FILLER}$",
    re.IGNORECASE,
)
# "no X experience", "no X is needed"
NO_BEFORE = re.compile(rf"\bno\s+{FILLER}$", re.IGNORECASE)
NO_AFTER = re.compile(rf"\s+(?:{NOUN}|(?:is\s+)?{NEEDED})(?:\s+(?:is\s+)?{NEEDED})?", re.IGNORECASE)
# "X is not required", but not "X is not required but a plus"
NOT_WANTED_AFTER = re.compile(
    rf"(?:\s+{NOUN})?\s*(?:[:(–-]\s*)?(?:(?:is|are)\s+)?(?:not|isn[’']t|aren[’']t)"
    rf"\s+(?:strictly\s+)?(?:{NEEDED}|a\s+requirement)"
    r"(?![^.;!?]{0,40}\b(?:preferred|a plus|bonus|nice to have|good to have|desirable)\b)",
    re.IGNORECASE,
)


@cache
def _any_skill() -> re.Pattern[str]:
    """One skill name or alias, the longest that fits."""
    terms = [term for name, aliases in _skills().items() for term in (name, *aliases)]
    pattern = "|".join(map(re.escape, sorted(terms, key=len, reverse=True)))
    return re.compile(_bounded(pattern), re.IGNORECASE)


def _lists(text: str, word: re.Pattern[str]) -> Iterator[tuple[list[re.Match], list[bool]]]:
    """Skills written as a list, and for each whether `word` joins it to the one before."""
    items: list[re.Match] = []
    joined: list[bool] = []
    for item in _any_skill().finditer(text):
        if items:
            gap = text[items[-1].end() : item.start()]
            if len(gap) <= 12 and (word.fullmatch(gap) or COMMA.fullmatch(gap)):
                items.append(item)
                joined.append(bool(word.fullmatch(gap)))
                continue
            yield items, joined
        items, joined = [item], [False]
    if items:
        yield items, joined


def _without_negated(line: str) -> str:
    line = " ".join(line.split())
    cut: list[tuple[int, int]] = []
    for items, joined in _lists(line, AND_OR):
        # Commas count only up to an "or": in "never used X, Y daily", Y is used.
        last = max((index for index, word in enumerate(joined) if word), default=0)
        for group in [items[: last + 1], *([item] for item in items[last + 1 :])]:
            start, end = group[0].start(), group[-1].end()
            offset = max(0, start - 60)
            before = line[offset:start]
            if cue := NOT_HAD_BEFORE.search(before):
                cut.append((offset + cue.start(), end))
            elif (cue := NO_BEFORE.search(before)) and (after := NO_AFTER.match(line, end)):
                cut.append((offset + cue.start(), after.end()))
            elif after := NOT_WANTED_AFTER.match(line, end):
                cut.append((start, after.end()))
    return _cut(line, cut)


def _cut(text: str, spans: list[tuple[int, int]]) -> str:
    """The text with each span, in order and apart, replaced by a space."""
    kept, done = [], 0
    for start, end in spans:
        kept.append(text[done:start])
        done = end
    return " ".join([*kept, text[done:]])


def affirmed(text: str) -> str:
    """The text without the skills it says are not had or not wanted."""
    return "\n".join(
        _without_negated(line) if CUE.search(line) else line for line in text.split("\n")
    )


def _name(term: str) -> str | None:
    """The dictionary name of a skill as written, or None if it is an ordinary word here."""
    for name, aliases in _skills().items():
        for known in (name, *aliases):
            if term == known or known not in AMBIGUOUS and term.lower() == known.lower():
                return name
    return None


def _same_kind(first: str, second: str) -> bool:
    return any(first in kind and second in kind for kind in KINDS)


def split_choices(text: str) -> tuple[list[tuple[str, ...]], str]:
    """The "A or B" choices in the text, and the text without the skills in them."""
    choices: list[tuple[str, ...]] = []
    cut: list[tuple[int, int]] = []
    for items, after_or in _lists(text, EITHER):
        names = [_name(item[0]) for item in items]
        floor, index = 0, 1
        while index < len(items):
            if not after_or[index]:
                index += 1
                continue
            start, end = index - 1, index
            while end + 1 < len(items) and after_or[end + 1]:
                end += 1
            while start > floor and _same_kind(names[start - 1], names[index - 1]):
                start -= 1
            group = tuple(dict.fromkeys(filter(None, names[start : end + 1])))
            if len(group) > 1:
                choices.append(group)
                cut.append((items[start].start(), items[end].end()))
            floor = index = end + 1
    return choices, _cut(text, cut)
