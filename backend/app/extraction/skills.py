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
    "Julia", "Helm", "Hive", "dbt", "Looker", "Mocha", "Cucumber", "Confluence", "Unity",
}  # fmt: skip
# Also English words, but seldom written with a capital. Outside a skills section they
# count only written exactly like this.
CAPITALISED = {"Bash", "Hibernate", "Maven", "Mongoose", "Svelte", "Swagger", "Tomcat"}
# Skills that are also a person's name or initial, such as "Ruby Sharma" or "Karthik R".
PERSON_NAMES = {
    "C", "Cassandra", "Cypress", "Dart", "Django", "Excel", "Go", "Haskell", "Helm", "Jenkins",
    "Julia", "Kafka", "Lua", "Maven", "Perl", "Postman", "R", "Ruby", "Rust", "Sass", "Scala",
    "Spark", "Spring", "Swift", "Unity",
}  # fmt: skip
# A skill whose name starts a longer one: "React Native" is not a mention of React.
NOT_FOLLOWED_BY = {"react": r"(?![\s-]+native\b)"}
# In "Django, MySQL or PostgreSQL" only the two databases are a choice. A comma list joins
# an "or" only as far back as its skills are of one kind.
KINDS = [
    {
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust", "Ruby", "PHP",
        "Kotlin", "Swift", "Scala", "R", "C", "Dart", "MATLAB", "Julia", "Perl", "Lua", "Haskell",
    },
    {"React", "Angular", "Vue.js", "Next.js", "Nuxt.js", "Svelte"},
    {
        "Node.js", "Express", "Django", "Flask", "FastAPI", "Spring", "Ruby on Rails", "Laravel",
        ".NET", "NestJS",
    },
    {
        "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "Elasticsearch", "Oracle",
        "DynamoDB", "Cassandra", "Snowflake", "MariaDB", "SQL Server", "Neo4j", "BigQuery",
        "Redshift", "Supabase",
    },
    {"AWS", "Azure", "GCP"},
    {"TensorFlow", "PyTorch", "Keras"},
    {"Jest", "JUnit", "pytest", "Vitest", "Mocha", "TestNG"},
    {"Selenium", "Cypress", "Playwright", "Appium"},
    {"Jenkins", "GitHub Actions", "CircleCI"},
    {"Maven", "Gradle"},
    {"Webpack", "Vite"},
    {"Kafka", "RabbitMQ"},
    {"Power BI", "Tableau", "Excel"},
]  # fmt: skip


def _bounded(pattern: str) -> str:
    # Not \b: it would find "C" inside "C++" and "C#".
    return rf"(?<![\w+#.])(?:{pattern})(?![\w+#]|\.\w)"


def _pattern(term: str, flags: int) -> re.Pattern[str]:
    after = NOT_FOLLOWED_BY.get(term.lower(), "")
    return re.compile(_bounded(re.escape(term) + after), flags)


@cache
def _skills() -> dict[str, list[str]]:
    return json.loads(SKILLS_FILE.read_text(encoding="utf-8"))


# A pattern with its letters. It is tried only on a text that has them, which keeps long
# texts quick to read.
Term = tuple[str, re.Pattern[str]]


@cache
def _dictionary() -> list[tuple[str, list[Term], list[Term]]]:
    """(name, patterns valid anywhere, patterns valid only in a skills section)."""
    entries = []
    for name, aliases in _skills().items():
        anywhere, strict = [], []
        for term in [name, *aliases]:
            letters = term.casefold()
            if term in AMBIGUOUS:
                strict.append((letters, _pattern(term, 0)))
            elif term in CAPITALISED:
                anywhere.append((letters, _pattern(term, 0)))
                strict.append((letters, _pattern(term, re.IGNORECASE)))
            else:
                anywhere.append((letters, _pattern(term, re.IGNORECASE)))
        entries.append((name, anywhere, strict))
    return entries


def _written(terms: list[Term], text: str, folded: str) -> bool:
    return any(letters in folded and pattern.search(text) for letters, pattern in terms)


def find_skills(text: str, skills_section: str = "") -> list[str]:
    """Return the dictionary skills named in the text, in dictionary order."""
    folded, listed = text.casefold(), skills_section.casefold()
    return [
        name
        for name, anywhere, strict in _dictionary()
        if _written(anywhere, text, folded) or _written(strict, skills_section, listed)
    ]


def is_skill(term: str) -> bool:
    """Whether the whole term is the name of a dictionary skill, in any case."""
    return bool(_any_skill().fullmatch(term))


def mentions(text: str, term: str) -> bool:
    """Whether the term is written in the text as a whole word, in any case."""
    return bool(_pattern(term, re.IGNORECASE).search(text))


def remove_skills(text: str) -> str:
    """The text without the names of dictionary skills."""
    folded = text.casefold()
    for _, anywhere, strict in _dictionary():
        for letters, pattern in (*anywhere, *strict):
            if letters in folded:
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
    r"(?![^.;!?]{0,40}\b(?:preferred|a plus|bonus|nice to have|good to have|desirable|desired"
    r"|helpful|useful|beneficial|welcomed?|appreciated|advantage|asset|optional)\b)",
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
            exact = known in AMBIGUOUS or known in CAPITALISED
            if term == known or not exact and term.lower() == known.lower():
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
