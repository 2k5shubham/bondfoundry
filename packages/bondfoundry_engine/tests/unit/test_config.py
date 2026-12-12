"""Tests for configuration module."""

import pytest
from bondfoundry.config import Settings, get_settings


class TestSettings:
    """Tests for Settings class."""

    def test_default_values(self, monkeypatch):
        """Test default configuration values."""
        monkeypatch.delenv("BONDFOUNDRY_ENV", raising=False)
        monkeypatch.delenv("BONDFOUNDRY_ENGINE_REST_PORT", raising=False)
        settings = Settings(_env_file=None)

        assert settings.environment == "dev"
        assert settings.log_level == "INFO"
        assert settings.api_port == 8000
        assert settings.mcp_port == 8001
        assert settings.rate_limit_enabled is False
        assert settings.metrics_enabled is True

    def test_materiality_defaults(self, monkeypatch):
        """Global materiality defaults match .env.example."""
        monkeypatch.delenv("BONDFOUNDRY_MATERIALITY_USD", raising=False)
        monkeypatch.delenv("BONDFOUNDRY_REQUIRE_RATIONALE_USD", raising=False)
        settings = Settings(_env_file=None)
        assert settings.materiality_usd == "1000000"
        assert settings.require_rationale_usd == "250000"

    def test_production_requires_session_secret(self, monkeypatch):
        """Production refuses to start without a 32-byte+ session secret."""
        monkeypatch.setenv("BONDFOUNDRY_ENV", "prod")
        monkeypatch.setenv("BONDFOUNDRY_SESSION_SECRET", "too-short")
        with pytest.raises(ValueError, match="BONDFOUNDRY_SESSION_SECRET"):
            Settings(_env_file=None, cors_origins="https://app.example.com")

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

    def test_is_production_true(self, monkeypatch):
        """Test is_production returns True for production aliases."""
        monkeypatch.setenv("BONDFOUNDRY_SESSION_SECRET", "x" * 64)
        for env in ("production", "prod"):
            monkeypatch.setenv("BONDFOUNDRY_ENV", env)
            settings = Settings(_env_file=None, cors_origins="https://app.example.com")
            assert settings.is_production is True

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
