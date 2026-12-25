import uuid
from datetime import UTC, datetime
from pathlib import PurePath

from app.parsing import extract_text
from app.schemas import Report
from app.scoring.quality import SCORING_VERSION, run_checks


def analyze(content: bytes, file_name: str) -> Report:
    text = extract_text(content, file_name)
    score, checks = run_checks(text)
    return Report(
        id=uuid.uuid4(),
        created_at=datetime.now(UTC),
        file_name=PurePath(file_name).name[-255:],
        score_type="resume_quality",
        scoring_version=SCORING_VERSION,
        overall_score=score,
        checks=checks,
    )
