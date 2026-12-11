import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


@dataclass(frozen=True)
class Settings:
    database_url: str
    supabase_url: str
    supabase_jwt_secret: str
    cors_origins: tuple[str, ...]

    @property
    def issuer(self) -> str:
        return f"{self.supabase_url.rstrip('/')}/auth/v1"

    @property
    def auth_configured(self) -> bool:
        return bool(self.supabase_url)


def load_settings() -> Settings:
    origins = os.environ.get("CORS_ORIGINS", "http://localhost:3000")
    return Settings(
        database_url=os.environ.get("DATABASE_URL", ""),
        supabase_url=os.environ.get("SUPABASE_URL", "").rstrip("/"),
        supabase_jwt_secret=os.environ.get("SUPABASE_JWT_SECRET", ""),
        cors_origins=tuple(origin.strip() for origin in origins.split(",") if origin.strip()),
    )
