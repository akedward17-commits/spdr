from pydantic_settings import BaseSettings, SettingsConfigDict
import os


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/spdr.db"

    def get_database_url(self) -> str:
        """Get database URL, converting Railway PostgreSQL format if needed"""
        url = os.getenv("DATABASE_URL", self.DATABASE_URL)

        # Railway provides postgresql:// but asyncpg needs postgresql+asyncpg://
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)

        # Railway's container filesystem is ephemeral — every redeploy wipes it.
        # If a Railway volume is attached, Railway sets RAILWAY_VOLUME_MOUNT_PATH,
        # so point the default SQLite file there instead of the throwaway ./data dir.
        if url == self.DATABASE_URL:
            volume_path = os.getenv("RAILWAY_VOLUME_MOUNT_PATH")
            if volume_path:
                return f"sqlite+aiosqlite:///{volume_path.rstrip('/')}/spdr.db"

        return url

    # football-data.org  (https://www.football-data.org/client/register)
    FOOTBALL_DATA_API_KEY: str = ""

    # The Odds API  (https://the-odds-api.com/#get-access)
    ODDS_API_KEY: str = ""

    # API-Football via RapidAPI  (https://rapidapi.com/api-sports/api/api-football)
    API_FOOTBALL_KEY: str = ""

    # Anthropic — Fable 5  (https://console.anthropic.com/)
    ANTHROPIC_API_KEY: str = ""

    # App
    APP_ENV: str = "development"
    SEASON: str = "2026"
    QUARTER_KELLY: float = 0.25                          # stake sizing multiplier

    # Comma-separated list of allowed frontend origins for CORS, e.g.
    # "https://spdr.up.railway.app,https://spdr.example.com"
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    def get_allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]


settings = Settings()
