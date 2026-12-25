import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def client(database_url: str | None) -> TestClient:
    return TestClient(create_app(Settings(_env_file=None, database_url=database_url)))


def test_health_without_database():
    response = client(None).get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert (body["status"], body["database"]) == ("ok", "not_configured")
    assert body["model"] in ("loaded", "not_loaded")


def test_health_reports_unreachable_database():
    response = client("postgresql://user:secret@127.0.0.1:1/none").get("/api/v1/health")

    assert response.json()["database"] == "unavailable"
    assert "secret" not in response.text


def test_health_with_database(database_url):
    assert client(database_url).get("/api/v1/health").json()["database"] == "ok"


@pytest.mark.parametrize(
    ("origin", "allowed"),
    [("http://localhost:5173", True), ("https://evil.example", False)],
)
def test_cors_allows_only_configured_origins(origin, allowed):
    response = client(None).get("/api/v1/health", headers={"Origin": origin})

    assert ("access-control-allow-origin" in response.headers) is allowed


def test_a_closing_slash_in_the_setting_does_not_break_cors():
    settings = Settings(_env_file=None, allowed_origins="https://app.example/")

    assert settings.origins == ["https://app.example"]
