from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    database_url: str | None = None
    allowed_origins: str = "http://localhost:5173"
    groq_api_key: SecretStr | None = None
    llm_enabled: bool = True
    # The free plan allows 100 requests a day; a little is kept back.
    llm_daily_limit: int = 90

    @property
    def origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]
