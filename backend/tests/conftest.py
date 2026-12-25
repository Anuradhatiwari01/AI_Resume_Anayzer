import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def api() -> TestClient:
    return TestClient(create_app(Settings(_env_file=None, database_url=None)))
