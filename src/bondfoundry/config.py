"""Application configuration."""

from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/bondfoundry"
    database_pool_size: int = 5
    database_max_overflow: int = 10

    # Messaging
    redis_url: str = "redis://localhost:6379"
    broker_type: str = Field(
        default="redis",
        description="Message broker type: redis, kafka, or sqs",
    )
    kafka_bootstrap_servers: str = Field(
        default="localhost:9092",
        description="Kafka bootstrap servers (comma-separated)",
    )
    kafka_consumer_group: str = "bondfoundry"

    # AWS (for SQS)
    aws_region: str = "us-east-1"
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
    sqs_queue_prefix: str = "bondfoundry-"

    # Application
    environment: str = "development"
    log_level: str = "INFO"
    log_json: bool = True
    secret_key: str = "dev-secret-key-change-in-production"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Authentication
    api_keys: str | None = Field(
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

    # Security
    disable_docs_in_production: bool = True
    max_upload_size_mb: int = 10
    max_csv_rows: int = 10000

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        """Validate critical settings for production environment."""
        if self.is_production:
            # Require secure secret key in production
            if self.secret_key == "dev-secret-key-change-in-production":
                raise ValueError(
                    "SECRET_KEY must be changed from default in production. "
                    "Generate with: openssl rand -hex 32"
                )
            if len(self.secret_key) < 32:
                raise ValueError("SECRET_KEY must be at least 32 characters in production")

            # Require explicit CORS origins in production
            if self.cors_origins == "*":
                raise ValueError(
                    "CORS_ORIGINS cannot be '*' in production. "
                    "Specify allowed origins as comma-separated list."
                )

            # Require authentication in production
            if not self.auth_enabled:
                raise ValueError("AUTH_ENABLED must be true in production")

            # Require API keys when auth is enabled
            if not self.api_keys:
                raise ValueError("API_KEYS must be configured when AUTH_ENABLED is true")

        return self

    @property
    def api_key_list(self) -> list[str]:
        """Parse API keys from comma-separated string."""
        if not self.api_keys:
            return []
        return [k.strip() for k in self.api_keys.split(",") if k.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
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
