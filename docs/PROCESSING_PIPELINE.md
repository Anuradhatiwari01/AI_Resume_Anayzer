# Processing pipeline

```
upload -> validate -> extract text -> clean -> sections -> resume facts
                                                             |
job description -> job facts ---------------------------------+
                                                             v
                                          match -> score -> recommend -> save
                                                             ^
                    LLM (optional), runs alongside: notes and advice only
```

## Stages

| # | Stage | Work | Failure |
|---|---|---|---|
| 1 | Validate | Extension, file signature, 5 MB, 10 PDF pages and 20,000 PDF objects, unzipped DOCX and XML size, 50,000 characters | Reject request |
| 2 | Extract text | PDF pages; DOCX paragraphs, tables, header and footer. One file at a time, to stay inside memory | `UNREADABLE_FILE` |
| 3 | Clean | Fix spacing, hyphenation and bullets; require about 200 characters | `NO_TEXT_FOUND` (often a scanned file) |
| 4 | Sections | Match headings and their aliases | Warning, treat as one block |
| 5 | Resume facts | Contact by pattern; skills from dictionary; date ranges to total years, overlaps merged; degrees | Missing values stay empty, never guessed |
| 6 | Job facts | Split required and preferred; skill requirements; minimum years; lines that describe duties | No job text: skip 6 and matching |
| 7 | LLM | One call in the background, see below. Its reply joins the report at the end | `ai.status = unavailable`, continue |
| 8 | Match | Skills: exact, alias or implied (PostgreSQL proves SQL). Duties: by meaning | Model unavailable: skills only, with a warning |
| 9 | Score | Weighted parts, see below | |
| 10 | Recommend | Rules from failed checks and missing skills, then LLM suggestions marked as AI | |
| 11 | Save | Report only; file and text are discarded | `INTERNAL` |

## Resume headings

A heading is a line on its own, or "Heading: content", from a fixed list in `app/extraction/sections.py`.

- "Interests", "Languages Known" and "Areas of Interest" belong to no section: they end the one above. Written as "Languages Known: C, Python", with skills on the same line, it stays where it is.
- "Relevant Coursework" is not a heading. It is part of the section above, usually education, and its skills are counted.
- Redaction does not treat the three headings of no section as headings, so they never shorten the removed top lines or end a personal details section.

## Skills dictionary

`app/data/skills.json` maps each skill to its other names. A skill counts when it is written as a whole word, and "React Native" is not also "React".

- **Words that are also English** ("Go", "Excel", "Helm") count only in a skills section or a job's list, written with that capital.
- **Words seldom written with a capital otherwise** ("Hibernate", "Swagger", "Bash") count anywhere with the capital, and in a skills section in any case.
- **Words that are also a person's name or initial** ("Ruby", "Julia", "R") do not stop the first line from being removed as the name before the LLM call.

The word lists are in `app/extraction/skills.py`.

## Negation and choices

**Negated skills** are ignored in the job, the resume and the AI notes. Only the skill list beside one of these phrases is dropped:

- Before it: "never used", "have not used", "not familiar with", "without using", "no experience with", "don't require".
- Around or after it: "no Java experience", "no Java needed", "Java is not required".

Other uses of "no" and "not" change nothing ("not only Python", "without downtime using Docker"), and "not required but a plus" stays preferred. A resume line that only says what was never done is not compared by meaning.

**Choices:** "Python or Java" is one requirement that either skill meets. It counts once, and when missing it is reported once, as "Python or Java". In "AWS, GCP or Azure" the comma items join the choice because all three are one kind (clouds); in "Django, MySQL or PostgreSQL" Django is not a database, so it is required by itself. The kinds are listed in `app/extraction/skills.py`. A skill that is also required by itself replaces the choice.

## Job sections

**Employer text** gives no skills, years or duties:

- A part under a heading such as "About us", "About Acme", "What we offer", "Benefits" or "Why join us". It ends at the next short line that looks like a heading, a line that introduces a list, or words to the applicant ("you will", "we are looking for", "required").
- With text on the same line ("About the company: we run Kafka"), only that line.
- A sentence such as "Our platform runs on Kafka".

**Optional skills** are those marked as not needed: "preferred", "nice-to-haves", "a big plus", "an added advantage", "ideally", "would be helpful", "brownie points" and similar. The words are listed in `app/jobs/__init__.py`. "The bonus service" and "optional two-factor login" mark nothing.

- Only the end is preferred in "Java is required, Redis is a plus" and "a message queue, ideally Kafka".
- Brackets cover their own skills, or the list item before them: "React (Redux is a plus)", "Git, Figma (optional)".
- Otherwise the whole sentence is preferred.

**The preferred part** ("Nice to have") ends at the next heading: one such as "What you will bring", or a short line ending in ":". A lead-in such as "Experience with:" does not end it.

When it is unclear, a line is counted: a lost requirement is worse than an extra one.

## The LLM call

- **Redaction first:** the lines above the first heading (name, address, contact), personal detail and reference sections, emails, phone numbers, links and the name are removed. This is best effort.
- **Input:** JSON holding the redacted resume (up to 8,000 characters), the job text (up to 4,000) and the skills the rules found missing. The report warns if text was cut.
- **Output (fixed JSON schema, no score field):** skills in the resume and the job, missing skills the resume shows in other words, a summary and up to 5 suggestions.
- **Settings:** `openai/gpt-oss-120b`, temperature 0, 8 s a try, 15 s in all, one retry. No retry after a rate limit or a refused key.
- **Budget:** every try takes one request from `llm_usage` (`LLM_DAILY_LIMIT`, 90 a day, UTC).
- **Never:** it does not output or change a score.

### What is believed from the reply

The resume and job text are untrusted, so the reply is too.

| Part | Kept when |
|---|---|
| Extra skill | The name is written in the text that was sent, is not already counted, and is not a phrase like "2+ years" |
| Skill in other words | It was missing, and the quoted line really is a resume line of 4 words or more |
| Suggestion | It names no skill the resume lacks, no number of years and no link |
| Summary | It names no skill the resume lacks, unless a quoted line backs it, and has no link. Kept whole or dropped |

A skill is shown by the resume when the rules found it, or a tool there proves it (PostgreSQL proves SQL).

## Limits from the Phase 0 tests

- At most 30 lines are embedded per analysis: up to 10 job requirements, the rest from the resume. Each is cut at 200 characters.
- Suggestions never tell the user to claim a skill or experience the resume does not show.
- Years of experience are a number, not a skill.

## Matching by meaning

- **Job lines:** required lines that describe work. Headings, text about the employer, lines that only list skills, and lines that ask for years are left out.
- **Resume lines:** experience and projects, bullet points first. Without those headings, everything except skills and education.
- A requirement counts when its closest resume line has a similarity of at least **0.66**. The report shows both lines.
- Skill names are never matched by meaning: "Java" scores 0.66 against a line about JavaScript.

The cut-off comes from the tuning half of `backend/tests/semantic_pairs.json`, labelled before measuring:

| Pairs | Matching, found | Unrelated, wrongly matched |
|---|---|---|
| Tuning | 15 of 18 | 0 of 20 |
| Held out | 9 of 12 | 1 of 14 |

The two groups overlap a little, so the cut-off prefers missing a match over claiming one that is not there.

## Scoring (version 5)

| Part | Weight | Measure |
|---|---|---|
| Required skills | 40 | Share of required skill requirements met |
| Relevant experience | 25 | Share of job requirements with a resume line close in meaning |
| Resume quality | 15 | Checks below |
| Preferred skills | 10 | Share of preferred skill requirements met |
| Years of experience | 10 | Found years against required years, capped at full marks |

- A part that does not apply (no preferred skills listed, no years stated, no duties listed, model unavailable) is dropped and the other weights are scaled to 100.
- Without a job description, the score is resume quality only.
- Any change to weights, dictionary or cut-offs raises `scoring_version`.

## Resume quality checks

Contact details present; experience, education and skills sections present, each with text under its heading; at least three bullets of three words or more; at least 30% of those bullets with a measured result; sensible length.

A measured result is money, a percentage, a change ("by 40", "top 10") or a count ("4 teams", "250 ms"). Years, `24/7` and digits inside names (`S3`, `HTML5`) do not count. A version followed by a word ("Java 8 streams") is still read as a count, and filler written in sentences under each heading still passes: these rules check form, not truth.

This is **not** a real ATS result. No standard ATS score exists, so the app calls it "resume quality".

## Resume dates

Years of experience come from ranges in the experience section. Each end is a year, or a month and year (`Jan 2023`, `Jan'23`, `06/2024`, `15 May 2024`), and the range may end in `Present`. Two short forms are also read: `May - Jul 2025`, and `2023 - 25` when the end is at most ten years later and only punctuation follows it.

## Caching

The same owner sending the same file, job description, job title and scoring version gets the stored report back without re-reading it. A report made while the embedding model or the LLM was unavailable is replaced, not reused, and keeps its address. So is one made while AI advice was off, once it is on. Any save for the same input keeps the stored address, including two identical uploads at once and an upload after the report expired but before it was purged. A cached report keeps its original years of experience, even if a current job has since grown longer.

## Known limits

Two-column PDFs can be read out of order. Text inside Word text boxes is not read. Scanned images cannot be read. Section headings come from a fixed list. Dates such as `May 15, 2024` or `15/05/2024` are not read, and numbers shaped like years, such as a line ending in "from 2000 - 10", can be counted. Skills missing from the dictionary are shown only by the LLM, and are not scored. Negation is read from fixed phrases within one line, so other wording ("Java is new to me") is missed, and skills outside the dictionary are not checked for it. In a comma list, skills of a kind that is not listed stay separate requirements. Employer text is found by fixed headings and phrases, so a company description under another heading, or a sentence such as "We use Kafka", still counts, and so does an unmarked short line in the middle of an employer part. Matching by meaning can be fooled by a shared word, such as sales "accounts" and user "accounts".
