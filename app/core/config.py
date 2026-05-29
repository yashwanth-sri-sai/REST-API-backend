from typing import List, Literal, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application Settings configuration class using Pydantic Settings v2.
    Loads and validates configuration from environment variables and an optional .env file.
    """
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    APP_NAME: str = "FastAPI GitHub Service"
    ENVIRONMENT: Literal["development", "production", "testing"] = "development"
    API_V1_STR: str = "/api/v1"

    # Database Configuration (PostgreSQL Async connection string)
    # Default local fallback is provided to avoid import validation failures in clean environments
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/github_metadata"
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30

    # GitHub Configuration
    GITHUB_API_BASE_URL: str = "https://api.github.com"
    GITHUB_TOKEN: str = ""
    REQUEST_TIMEOUT: float = 10.0

    # CORS Configuration
    BACKEND_CORS_ORIGINS: List[str] = ["*"]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        """
        Parses comma-separated strings from environment variables into a list of origins.
        """
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)


# Instantiate settings to be imported across the application
settings = Settings()
