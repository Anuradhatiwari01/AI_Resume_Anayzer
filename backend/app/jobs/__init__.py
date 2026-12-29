import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from app.extraction.skills import affirmed, find_skills, remove_skills, split_choices

# "a big plus", "an added advantage"
_ADJECTIVE = (
    r"(?:(?:big|huge|strong|definite|distinct|added|additional|major|real|clear|great|nice) )?"
)
# Ways of saying a skill is optional. Words with an everyday use ("bonus", "optional", "helpful")
# count only in the phrases that mean it: "the bonus service" and "optional login" do not.
PREFERRED = re.compile(
    r"\b(?:preferred|preferably|ideally|desirable|advantageous|even better if"
    r"|(?:nice|good)[ -]to[ -]haves?|(?:great|nice|ideal|amazing) if|love (?:it )?if"
    r"|brownie points|extra credit|plus points?|bonus (?:points?|if|for|skills|qualifications)"
    r"|preference (?:(?:will|may) be |is )?(?:given|for)|desired (?:qualifications|but)"
    r"|(?:is|are|highly) desired|(?:make|makes|help|helps) you stand out"
    r"|(?:added|additional) advantage|(?:is|are|but) optional|optional (?:skills|qualifications)"
    rf"|an? {_ADJECTIVE}plus"
    rf"|an? {_ADJECTIVE}(?:bonus|advantage)"
    r"(?=\s*(?:$|[.,;:!()–-]|(?:if|for|but|to|in|here|too|as|and|though)\b))"
    rf"|(?:is|are|be|considered) (?:an? )?{_ADJECTIVE}assets?(?! management)"
    r"|(?:have|has|gives? you) an (?:added |extra )?edge(?! (?:computing|device))"
    r"|(?:is|be|also|highly) (?:(?:very|highly|also|really) )?(?:helpful|useful|beneficial)"
    r"(?! (?:to|for) (?!(?:this|the) (?:role|position|job)))"
    r"|(?:is|are|be) (?:(?:very|highly|also|much) )?(?:appreciated|welcomed?))\b"
    r"|^even better\b|^pluses\b|(?:^|\()\s*(?:bonus|optional)\b(?=\s*(?:[:)–-]|$))",
    re.IGNORECASE,
)
# In "Kafka is required, Redis is a plus" or "a queue, ideally Kafka" only the end is optional.
NEEDED_THEN = re.compile(
    r"(?<!not )\b(?:required|mandatory|essential|needed|a must)\b\s*"
    r"(?:,\s*(?:(?:and|but|while)\s+)?|(?:and|but|while)\s+)",
    re.IGNORECASE,
)
THEN_OPTIONAL = re.compile(
    r"(?:,\s*|\s)(?:(?:and|but)\s+)?(?=(?:ideally|preferably)\b)"
    r"|,\s*(?:(?:and|but)\s+)?(?=(?:bonus (?:points|if)|even better if)\b)",
    re.IGNORECASE,
)
BRACKETS = re.compile(r"\(([^()]*)\)")
REQUIRED = re.compile(
    r"\b(?:required|requirements|must[ -]have|mandatory|qualifications|responsibilities|skills)\b",
    re.IGNORECASE,
)
# "2+ years", "3-5 years" or "2 years of experience". The lower bound counts.
YEARS = re.compile(
    r"(\d{1,2}(?:\.\d)?)\s*(?:\+|(?:-|–|to)\s*\d{1,2}\s*\+?)?\s*(?:years?|yrs?)\b", re.IGNORECASE
)
# Lines about the employer, not about the person wanted.
ABOUT_EMPLOYER = re.compile(
    r"\b(?:we(?: are|'re)(?! (?:looking|seeking|hiring))|we offer|about us|founded|benefits|perks"
    r"|salary|equal opportunity|apply (?:now|today|here|by|online))\b|^our (?:company|mission)\b",
    re.IGNORECASE,
)
# Headings of the parts that describe the employer. Skills there are not asked for.
EMPLOYER_HEADING = re.compile(
    r"about (?:us|(?:the|our) (?:company|team|organi[sz]ation)"
    # "About Acme", but not "About the role". A name starts with a capital letter.
    r"|(?!(?:(?:the|this|your) )?(?:role|job|position|internship|opportunity|work|program|project"
    r"|candidate|ideal|you)\b)(?-i:[A-Z][\w&.'’-]*(?: [A-Z&][\w&.'’-]*){0,3}))"
    r"|who we are|what we (?:offer|do)|we offer"
    r"|(?:the )?company(?: (?:overview|description|profile))?"
    r"|our (?:company|story|mission|products?)|what you(?:['’]ll| will)? get"
    r"|(?:perks|benefits)(?: (?:and|&) (?:perks|benefits))?"
    r"|why (?:us|(?:join|work)\b[a-z&.'’ -]*)\??|life at [a-z&.'’ -]+",
    re.IGNORECASE,
)
# Headings of the parts about the job or the person wanted.
ROLE_HEADING = re.compile(
    r"(?:what|who) (?:you|we)\b.*"
    r"|(?:about )?(?:(?:the|this|your) )?(?:role|job|position|internship)"
    r"|about you|your (?:profile|tasks)|(?:key )?(?:responsibilities|duties)"
    r"|(?:the )?ideal candidate|eligibility|(?:tech(?:nology)? )?stack|day[ -]to[ -]day",
    re.IGNORECASE,
)
# "Any of the following:" or "Experience with:" continues the section above.
LEAD_IN = re.compile(r"\b(?:following|such as|like|including|these)\b|\b(?:with|in|of)$", re.I)
# Speaks to or about the applicant, so it is not about the employer.
TO_APPLICANT = re.compile(
    r"\b(?:looking for|seeking|hiring|needs? (?:a|an)"
    r"|we(?: are|['’]re)? (?:need|expect|require|want)"
    r"|you (?:are|have|bring|know|must|need|should|will)|you['’](?:ll|re|ve|d)|candidate|required"
    r"|requirements|qualifications|responsibilities|must[ -]have|mandatory)\b"
    r"|^(?:experience (?:with|in)|knowledge of|proficiency in|familiarity with|strong)\b",
    re.IGNORECASE,
)
# "Our platform runs on Kafka", outside any employer part.
EMPLOYER_SENTENCE = re.compile(
    r"our (?:company|products?|platform|app|website|(?:(?:engineering|product|development) )?team) "
    r"(?:is|are|runs|uses?|deploys|has|have|serves|builds|powers|helps|processes|works)\b",
    re.IGNORECASE,
)
# Words left over when a line only asks for skills.
FILLER = set(
    "an and at of in or the to we you is with have need experience work "
    "skills knowledge strong good using required must".split()
)
MAX_REQUIREMENTS = 10


@dataclass
class JobFacts:
    # One entry is one requirement: any skill in it meets it.
    required: list[tuple[str, ...]] = field(default_factory=list)
    preferred: list[tuple[str, ...]] = field(default_factory=list)
    min_years: float | None = None
    requirements: list[str] = field(default_factory=list)


def _requirement(segment: str, is_list_item: bool) -> str | None:
    """The part of a line that describes work to be done, if any.

    Lines that only name skills or ask for years are left out: those have their own score parts.
    """
    label, colon, rest = segment.partition(":")
    if colon and (REQUIRED.search(label) or PREFERRED.search(label)):
        segment = rest.strip()
    if segment.endswith(":") or ABOUT_EMPLOYER.search(segment) or YEARS.search(segment):
        return None
    without_skills = remove_skills(segment)
    if not is_list_item and without_skills == segment:
        # Most likely a heading or a job title.
        if len(segment.split()) <= (3 if segment.endswith(".") else 5):
            return None
    words = re.findall(r"[a-z]\w+", without_skills.lower())
    return segment if len([word for word in words if word not in FILLER]) >= 2 else None


def _is_heading(segment: str) -> bool:
    return segment.endswith(":") or len(segment.split()) <= 4 and "," not in segment


def _is_list_item(line: str) -> bool:
    return line.lstrip().startswith(("- ", "•", "* "))


def _split_optional(text: str) -> tuple[str, str]:
    """The part of a sentence that is asked for, and the part that is optional."""
    if not PREFERRED.search(text):
        return text, ""
    label, colon, _ = text.partition(":")
    if colon and PREFERRED.search(label):
        return "", text

    # "(Redis is a plus)" covers its own skills, "(preferred)" the list item before it.
    kept, extras, done = [], [], 0
    for bracket in BRACKETS.finditer(text):
        if not PREFERRED.search(bracket[1]):
            continue
        before = text[done : bracket.start()]
        if find_skills(bracket[1], bracket[1]):
            extras.append(bracket[1])
        else:
            start = max(before.rfind(","), before.rfind(";")) + 1
            extras.append(before[start:])
            before = before[:start]
        kept.append(before)
        done = bracket.end()
    needed = " ".join([*kept, text[done:]]).strip(" ,")
    if not PREFERRED.search(needed):
        return needed, ", ".join(extras)

    cut = THEN_OPTIONAL.search(needed) or NEEDED_THEN.search(needed)
    if cut:
        first, last = needed[: cut.end()], needed[cut.end() :]
        # A lone "ideally" at the end is about what stands before it.
        if PREFERRED.search(last) and not PREFERRED.search(first) and len(last.split()) > 1:
            return first.strip(" ,"), ", ".join([last, *extras])
    return "", text


def _about_the_job(text: str) -> Iterator[tuple[str, bool] | None]:
    """The sentences that are not about the employer, and whether a list follows each one.

    None marks the start of a new section.

    When it is unclear, a sentence is kept: a lost requirement is worse than an extra one.
    """
    in_employer = False
    lines = [line for line in text.splitlines() if line.strip()]
    for line, following in zip(lines, [*lines[1:], ""], strict=True):
        bare = line.strip(" •*-_#\t")
        this_line_only = False
        if bare and not _is_list_item(line):
            title, colon, rest = (part.strip(" *_") for part in bare.partition(":"))
            # A heading is short. This also keeps the patterns away from long lines.
            short = len(title) <= 60 and len(title.split()) <= 7
            if short and EMPLOYER_HEADING.fullmatch(title):
                # "About us: we run Kafka" says nothing about the lines below it.
                this_line_only = bool(rest) and not in_employer
                in_employer = True
                yield None
            elif in_employer:
                labelled = colon and (REQUIRED.search(title) or PREFERRED.search(title))
                # A short line, or one that introduces a list, is the next heading.
                alone = (_is_heading(bare) or _is_list_item(following)) and bare[-1] != "."
                if alone or labelled or short and ROLE_HEADING.fullmatch(title):
                    in_employer = False
                    yield None
            elif short and (
                ROLE_HEADING.fullmatch(title)
                or (colon and not rest and len(title.split()) <= 6 and not LEAD_IN.search(title))
            ):
                yield None

        # A dot inside "Node.js" does not end a sentence.
        for sentence in re.split(r"(?<=[.;!?])\s+", line):
            segment = sentence.strip(" •*-\t")
            if not segment:
                continue
            to_applicant = TO_APPLICANT.search(segment)
            if in_employer and to_applicant:
                in_employer = False
                yield None
            if not in_employer and (to_applicant or not EMPLOYER_SENTENCE.match(segment)):
                yield sentence, _is_list_item(following) and not _is_list_item(line)
        if this_line_only:
            in_employer = False


def _narrowest(
    choices: dict[frozenset, tuple[str, ...]], required: list[tuple[str, ...]] = ()
) -> list[tuple[str, ...]]:
    """Drop a choice that a stricter one already asks for: "Python or Java" beside "Python"."""
    return [
        choice
        for names, choice in choices.items()
        if not any(other < names for other in choices)
        and not any(names.issuperset(other) for other in required)
    ]


def analyze_job(text: str) -> JobFacts:
    """Split a job description into required skills, preferred skills and years."""
    required: dict[frozenset, tuple[str, ...]] = {}
    preferred: dict[frozenset, tuple[str, ...]] = {}
    years: list[float] = []
    requirements: dict[str, None] = {}
    under_preferred = False

    for item in _about_the_job(text):
        if item is None:
            under_preferred = False
            continue
        sentence, introduces_list = item
        segment = sentence.strip(" •*-\t")
        stated = affirmed(segment)
        if PREFERRED.search(segment):
            # "Nice to have" heads a section. "- Redis (preferred)" is about itself only.
            title = introduces_list and ":" not in segment and not segment.endswith(".")
            heads = _is_heading(segment) or (title and len(segment.split()) <= 7)
            titled = segment.endswith(":") or title and PREFERRED.match(segment)
            if heads and (titled or not find_skills(segment)):
                under_preferred = True
        elif _is_heading(segment) and REQUIRED.search(stated):
            under_preferred = False
        # A label at the start of a line applies to that line only.
        label = segment.split(":", 1)[0] if ":" in segment else ""
        if under_preferred and not REQUIRED.search(label):
            asked, extra = "", stated
        else:
            asked, extra = _split_optional(stated)

        for part, target in ((asked, required), (extra, preferred)):
            choices, rest = split_choices(part)
            # Short names such as "Go" count only where the text is clearly a list.
            listed = rest if "," in segment or label else ""
            for choice in [(name,) for name in find_skills(rest, listed)] + choices:
                target.setdefault(frozenset(choice), choice)

        is_list_item = sentence.lstrip().startswith(("-", "•", "*"))
        if asked and (wanted := _requirement(asked, is_list_item)):
            requirements[wanted] = None

        if "+" in segment or "experience" in segment.lower():
            years.extend(float(match) for match in YEARS.findall(asked))

    needed = _narrowest(required)
    return JobFacts(
        required=needed,
        preferred=_narrowest(preferred, needed),
        min_years=max(years, default=None),
        requirements=list(requirements)[:MAX_REQUIREMENTS],
    )
