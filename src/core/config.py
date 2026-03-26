import yaml
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """
    Loads all configuration from environment variables.
    pydantic-settings automatically reads from .env file
    and validates types. If a required variable is missing,
    the app fails immediately with a clear error message.
    """

    # Redis
    redis_host: str = Field(default="localhost")
    redis_port: int = Field(default=6379)
    redis_password: str = Field(default="")
    redis_db: int = Field(default=0)

    # Application
    app_host: str = Field(default="0.0.0.0")
    app_port: int = Field(default=8000)
    log_level: str = Field(default="INFO")
    environment: str = Field(default="development")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


def load_rules() -> dict:
    """
    Reads config/rules.yaml and returns it as a Python dictionary.
    This is called once at startup and cached.
    """
    # Find the rules.yaml file relative to this project
    base_dir = Path(__file__).resolve().parent.parent.parent
    rules_path = base_dir / "config" / "rules.yaml"

    if not rules_path.exists():
        raise FileNotFoundError(f"Rules file not found at: {rules_path}")

    with open(rules_path, "r") as f:
        return yaml.safe_load(f)


# Single instance used across the entire app
# Any file can do: from src.core.config import settings
settings = Settings()
