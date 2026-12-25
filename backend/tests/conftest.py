import os
import secrets

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.config import BACKEND_DIR, Settings
from app.main import create_app

# The local database from compose.yaml. Tests use their own owner tokens, so they
# do not disturb anything already stored there.
DATABASE_URL = os.getenv("TEST_DATABASE_URL", "postgresql://resume:resume@127.0.0.1:5434/resume")


def new_token() -> str:
    return secrets.token_urlsafe(32)


@pytest.fixture(scope="session")
def database_url() -> str:
    config = Config(BACKEND_DIR / "alembic.ini")
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.attributes["database_url"] = DATABASE_URL
    try:
        command.upgrade(config, "head")
    except Exception as error:
        pytest.fail(f"No database. Run: docker compose up -d db ({type(error).__name__})")
    return DATABASE_URL


@pytest.fixture
def api(database_url):
    # No key, even if the shell has one: tests never call the real model.
    # Every test client has the same address and counts stay in the database: no limit here.
    settings = Settings(
        _env_file=None, database_url=database_url, groq_api_key=None, uploads_per_day=1_000_000
    )
    app = create_app(settings)
    with TestClient(app, headers={"X-Owner-Token": new_token()}) as client:
        yield client
