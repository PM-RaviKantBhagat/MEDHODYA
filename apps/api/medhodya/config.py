from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read from MEDHODYA_* environment variables. See .env.example."""

    model_config = SettingsConfigDict(env_prefix="MEDHODYA_")

    # A private test copy with no database and no accounts: only the endpoints that need neither are served.
    test_site: bool = False
    database_url: str = ""
    # Where this process fetches the public signing keys.
    supabase_url: str = ""
    # The "iss" value inside tokens, when it differs from supabase_url (for example inside a container).
    token_issuer: str | None = None
    # Comma-separated web origins allowed to call the API.
    web_origins: str = ""
    # Shows readings that no Jyotishi has approved. For local work and the reviewer only, never for users.
    show_candidate_readings: bool = False

    @model_validator(mode="after")
    def _complete(self) -> "Settings":
        if not self.test_site and not (self.database_url and self.supabase_url):
            raise ValueError("MEDHODYA_DATABASE_URL and MEDHODYA_SUPABASE_URL are required")
        return self

    @property
    def issuer(self) -> str:
        return self.token_issuer or f"{self.supabase_url.rstrip('/')}/auth/v1"

    @property
    def jwks_url(self) -> str:
        return f"{self.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"

    @property
    def allowed_origins(self) -> list[str]:
        return [o.strip() for o in self.web_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # values come from the environment
