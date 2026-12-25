import json
import re
from functools import cache
from pathlib import Path

SKILLS_FILE = Path(__file__).resolve().parents[1] / "data" / "skills.json"

# Also ordinary English words or single letters. These count only inside a skills
# section, written exactly like this.
AMBIGUOUS = {
    "Go", "R", "C", "Rust", "Swift", "Spring", "Express", "Excel", "Node", "Rails",
    "Communication", "Leadership",
}  # fmt: skip


def _pattern(term: str, flags: int) -> re.Pattern[str]:
    # Not \b: it would find "C" inside "C++" and "C#".
    return re.compile(rf"(?<![\w+#.]){re.escape(term)}(?![\w+#]|\.\w)", flags)


@cache
def _dictionary() -> list[tuple[str, list[re.Pattern[str]], list[re.Pattern[str]]]]:
    """(name, patterns valid anywhere, patterns valid only in a skills section)."""
    entries = []
    for name, aliases in json.loads(SKILLS_FILE.read_text(encoding="utf-8")).items():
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
