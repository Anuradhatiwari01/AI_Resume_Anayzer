"""Matching by meaning: job requirements against the lines that describe work."""

import logging
import threading
import traceback
from typing import Literal

import numpy as np

from app.extraction.contact import EMAIL, PHONE
from app.extraction.skills import affirmed
from app.logs import request_id
from app.matching.skills import evidence_line
from app.scoring.quality import BULLET

MODEL_NAME = "BAAI/bge-small-en-v1.5"
# Set from the tuning pairs in tests/semantic_pairs.json. Matching and unrelated pairs
# overlap from 0.63 to 0.65. This is above the overlap: missing a match is better than
# claiming experience the resume does not show.
CUT_OFF = 0.66
# Job and resume lines together. More would take too long on the free server.
MAX_LINES = 30
MIN_LINE_WORDS = 4
MAX_LINE_CHARS = 200

logger = logging.getLogger(__name__)
# Also keeps one analysis at a time in the model, to stay inside the memory limit.
_lock = threading.Lock()
_model = None
_failed = False

ModelStatus = Literal["loaded", "not_loaded", "unavailable"]


def model_status() -> ModelStatus:
    """What the last use of the model found. Asking does not load it."""
    if _failed:
        return "unavailable"
    return "loaded" if _model else "not_loaded"


def load_model():
    """Load the model once; the first time it may need to be downloaded."""
    global _model
    if _model is None:
        # Imported here so that the server still starts if the library is broken.
        from fastembed import TextEmbedding

        _model = TextEmbedding(MODEL_NAME, threads=1)
    return _model


def _embed(texts: list[str]) -> np.ndarray:
    global _failed
    with _lock:
        try:
            vectors = np.array(list(load_model().embed(texts, batch_size=8)))
        except Exception:
            _failed = True
            raise
        _failed = False
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def warm_up() -> None:
    """Load the model when the server starts, so the first visitor does not wait for it."""
    try:
        _embed(["warm up"])
    except Exception:
        logger.exception("Embedding model unavailable")


def work_lines(text: str, sections: dict[str, str]) -> list[str]:
    """The resume lines that describe work, bullet points first."""

    def usable(block: str) -> list[str]:
        lines = sorted(block.splitlines(), key=lambda line: not BULLET.match(line))
        return [
            line.strip(" •▪●‣◦*-")
            for line in lines
            # A line that only says what was never done is not experience.
            if len(affirmed(line).split()) >= MIN_LINE_WORDS
            and not EMAIL.search(line)
            and not PHONE.search(line)
        ]

    lines = usable("\n".join(sections.get(name, "") for name in ("experience", "projects")))
    if not lines:
        # No usable headings: take everything that is not a list of skills or studies.
        other = {
            line for name in ("skills", "education") for line in sections.get(name, "").splitlines()
        }
        lines = usable("\n".join(line for line in text.splitlines() if line not in other))
    return list(dict.fromkeys(lines))


def match_requirements(
    requirements: list[str], lines: list[str]
) -> list[tuple[str, str | None]] | None:
    """Pair each requirement with its closest line, or with None if none is close enough.

    Returns None when the model is unavailable.
    """
    lines = lines[: MAX_LINES - len(requirements)]
    if not lines:
        return [(evidence_line(requirement), None) for requirement in requirements]
    try:
        vectors = _embed([text[:MAX_LINE_CHARS] for text in (*requirements, *lines)])
    except Exception as error:
        # The download, the runtime and memory can each fail in their own way.
        # Not logger.exception: the message can hold resume or job text.
        logger.error(
            "request_id=%s Embedding model unavailable: %s\n%s",
            request_id.get(),
            type(error).__name__,
            "".join(traceback.format_tb(error.__traceback__)),
        )
        return None
    scores = vectors[: len(requirements)] @ vectors[len(requirements) :].T
    return [
        (
            evidence_line(requirement),
            evidence_line(lines[row.argmax()]) if row.max() >= CUT_OFF else None,
        )
        for requirement, row in zip(requirements, scores, strict=True)
    ]
