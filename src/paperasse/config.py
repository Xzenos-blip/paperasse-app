"""Configuration lue dans les variables d'environnement (préfixe PAPERASSE_)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PAPERASSE_", env_file=".env", extra="ignore")

    # Base de données (format SQLAlchemy)
    database_url: str = "postgresql+psycopg://paperasse:paperasse@localhost:5432/paperasse"

    # Serveur HTTP de l'API
    host: str = "0.0.0.0"
    port: int = 8000

    log_level: str = "INFO"

    # Worker de rappels
    worker_interval_seconds: int = 300
    notifier: str = "log"  # "log" ou "ntfy"
    ntfy_server: str = "https://ntfy.sh"
    ntfy_topic: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
