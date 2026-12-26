from functools import lru_cache

from pydantic import AliasChoices, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read from MEDHODYA_* environment variables. See .env.example."""

    model_config = SettingsConfigDict(env_prefix="MEDHODYA_", populate_by_name=True)

    # A copy with no database and no accounts: only the endpoints that need neither are served.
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
    # The reviewer's desk quotes rules nobody has approved. Closed on a site without accounts, unless set.
    review_desk: bool | None = None

    # Optional. Without a key the Companion answers from saved answers and the Library alone.
    gemini_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("MEDHODYA_GEMINI_API_KEY", "GEMINI_API_KEY")
    )
    # Tried in this order. The next one is used when a free limit is reached.
    gemini_models: str = "gemini-3.8-flash,gemini-3.5-flash-lite"
    # Most questions sent to Google in a day by one running copy, below the free limit.
    ai_daily_limit: int = 200

    @model_validator(mode="after")
    def _complete(self) -> "Settings":
        if not self.test_site and not (self.database_url and self.supabase_url):
            raise ValueError("MEDHODYA_DATABASE_URL and MEDHODYA_SUPABASE_URL are required")
        if self.test_site and self.show_candidate_readings:
            raise ValueError("readings nobody has approved are never shown on a site that others can open")
        return self

    @property
    def desk_open(self) -> bool:
        return not self.test_site if self.review_desk is None else self.review_desk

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
