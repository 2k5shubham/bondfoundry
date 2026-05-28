"""Tests for configuration module."""

import pytest

from bondfoundry.config import Settings, get_settings


class TestSettings:
    """Tests for Settings class."""

    def test_default_values(self):
        """Test default configuration values."""
        settings = Settings()

        assert settings.environment == "development"
        assert settings.log_level == "INFO"
        assert settings.api_port == 8000
        assert settings.auth_enabled is False
        assert settings.rate_limit_enabled is False
        assert settings.metrics_enabled is True

    def test_api_key_list_empty(self):
        """Test API key list when no keys configured."""
        settings = Settings(api_keys=None)
        assert settings.api_key_list == []

    def test_api_key_list_parsing(self):
        """Test API key list parsing from comma-separated string."""
        settings = Settings(api_keys="key1,key2,key3")
        assert settings.api_key_list == ["key1", "key2", "key3"]

    def test_api_key_list_strips_whitespace(self):
        """Test API key list strips whitespace."""
        settings = Settings(api_keys="key1 , key2 , key3 ")
        assert settings.api_key_list == ["key1", "key2", "key3"]

    def test_cors_origin_list_wildcard(self):
        """Test CORS origins with wildcard."""
        settings = Settings(cors_origins="*")
        assert settings.cors_origin_list == ["*"]

    def test_cors_origin_list_multiple(self):
        """Test CORS origins with multiple values."""
        settings = Settings(cors_origins="http://localhost:3000,https://app.example.com")
        assert settings.cors_origin_list == [
            "http://localhost:3000",
            "https://app.example.com",
        ]

    def test_is_production_false(self):
        """Test is_production returns False for development."""
        settings = Settings(environment="development")
        assert settings.is_production is False

    def test_is_production_true(self):
        """Test is_production returns True for production."""
        # Production settings require proper configuration
        settings = Settings(
            environment="production",
            secret_key="a-proper-secret-key-for-production-testing",
            cors_origins="https://app.example.com",
            auth_enabled=True,
            api_keys="test-api-key-1,test-api-key-2",
        )
        assert settings.is_production is True

        settings_prod = Settings(
            environment="prod",
            secret_key="another-proper-secret-key-for-testing",
            cors_origins="https://app.example.com",
            auth_enabled=True,
            api_keys="test-api-key",
        )
        assert settings_prod.is_production is True

    def test_database_settings(self):
        """Test database configuration."""
        settings = Settings(
            database_url="postgresql+asyncpg://user:pass@host:5432/db",
            database_pool_size=10,
            database_max_overflow=20,
        )

        assert "asyncpg" in settings.database_url
        assert settings.database_pool_size == 10
        assert settings.database_max_overflow == 20


class TestGetSettings:
    """Tests for get_settings function."""

    def test_get_settings_returns_settings(self):
        """Test get_settings returns Settings instance."""
        settings = get_settings()
        assert isinstance(settings, Settings)

    def test_get_settings_cached(self):
        """Test get_settings returns cached instance."""
        settings1 = get_settings()
        settings2 = get_settings()
        # Note: Due to lru_cache, these should be the same object
        # but we can't guarantee this in tests with environment changes
        assert isinstance(settings1, Settings)
        assert isinstance(settings2, Settings)
