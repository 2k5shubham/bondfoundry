"""Application configuration."""

from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/bondfoundry"
    database_pool_size: int = 5
    database_max_overflow: int = 10

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Application
    environment: str = "development"
    log_level: str = "INFO"
    log_json: bool = True
    secret_key: str = "dev-secret-key-change-in-production"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Authentication
    api_keys: Optional[str] = Field(
        default=None,
        description="Comma-separated list of valid API keys",
    )
    auth_enabled: bool = False

    # Rate Limiting
    rate_limit_enabled: bool = False
    rate_limit_rpm: int = 60  # requests per minute

    # Metrics
    metrics_enabled: bool = True

    # Market Data
    ecb_api_base_url: str = "https://data.ecb.europa.eu/api/data"
    ust_api_base_url: str = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service"

    # CORS
    cors_origins: str = "*"

    @property
    def api_key_list(self) -> List[str]:
        """Parse API keys from comma-separated string."""
        if not self.api_keys:
            return []
        return [k.strip() for k in self.api_keys.split(",") if k.strip()]

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        if self.cors_origins == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.environment.lower() in ("production", "prod")


@lru_cache
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()
