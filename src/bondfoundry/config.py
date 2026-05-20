"""Application configuration."""

from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    # Database
    database_url: str = "postgresql://postgres:postgres@localhost:5432/bondfoundry"
    
    # Redis
    redis_url: str = "redis://localhost:6379"
    
    # Application
    environment: str = "development"
    log_level: str = "INFO"
    secret_key: str = "dev-secret-key"
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    # Market Data
    ecb_api_base_url: str = "https://data.ecb.europa.eu/api/data"
    ust_api_base_url: str = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service"
    
    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()
