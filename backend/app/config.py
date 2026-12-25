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
    # New reports one network address may make in a day, so one visitor cannot use it all up.
    uploads_per_day: int = 20
    # The header a trusted proxy puts the visitor's address in. Empty: use the connection's.
    client_ip_header: str = ""

    @property
    def origins(self) -> list[str]:
        # A browser sends an origin without the closing slash an address bar shows.
        origins = (origin.strip().rstrip("/") for origin in self.allowed_origins.split(","))
        return [origin for origin in origins if origin]
