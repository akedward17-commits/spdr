from pydantic_settings import BaseSettings, SettingsConfigDict
import os
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # ── Database ──────────────────────────────────────────────────────────────
    # Railway: add a PostgreSQL plugin and it will inject DATABASE_URL automatically.
    # The helper below converts the Railway-provided postgresql:// URL to the
    # postgresql+asyncpg:// scheme required by async SQLAlchemy.
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/spdr.db"

    def get_database_url(self) -> str:
        """Get database URL, converting Railway PostgreSQL format if needed."""
        url = os.getenv("DATABASE_URL", self.DATABASE_URL)

        # Railway provides postgresql:// but asyncpg needs postgresql+asyncpg://
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)

        return url

    # ── CORS ──────────────────────────────────────────────────────────────────
    # Railway: set ALLOWED_ORIGINS to your frontend Railway domain, e.g.:
    #   ALLOWED_ORIGINS=https://spdr-frontend.up.railway.app
    # Separate multiple origins with commas. Defaults to localhost for local dev.
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    def get_allowed_origins(self) -> List[str]:
        """Parse comma-separated ALLOWED_ORIGINS into a list."""
        raw = os.getenv("ALLOWED_ORIGINS", self.ALLOWED_ORIGINS)
        return [origin.strip() for origin in raw.split(",") if origin.strip()]

    # ── football-data.org ─────────────────────────────────────────────────────
    # Optional. Register free at: https://www.football-data.org/client/register
    # Railway: add as a service variable named FOOTBALL_DATA_API_KEY
    FOOTBALL_DATA_API_KEY: str = ""

    # ── The Odds API ──────────────────────────────────────────────────────────
    # Optional. Register free at: https://the-odds-api.com/#get-access
    # Railway: add as a service variable named ODDS_API_KEY
    ODDS_API_KEY: str = ""

    # ── API-Football via RapidAPI ─────────────────────────────────────────────
    # Optional. Register free at: https://rapidapi.com/api-sports/api/api-football
    # Railway: add as a service variable named API_FOOTBALL_KEY
    API_FOOTBALL_KEY: str = ""

    # ── Anthropic (Claude AI) ─────────────────────────────────────────────────
    # Optional. Enables AI-powered narrative predictions.
    # Get key at: https://console.anthropic.com/
    # Railway: add as a service variable named ANTHROPIC_API_KEY
    ANTHROPIC_API_KEY: str = ""

    # ── App settings ──────────────────────────────────────────────────────────
    APP_ENV: str = "development"
    SEASON: str = "2025"
    QUARTER_KELLY: float = 0.25  # stake sizing multiplier (0.25 = quarter-Kelly)


settings = Settings()
