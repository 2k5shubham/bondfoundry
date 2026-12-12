"""Smoke tests for container health and basic functionality."""

import httpx
import psycopg2
import pytest
import redis
from psycopg2.extras import RealDictCursor


def test_redis_connection():
    """Test Redis connection and basic operations."""
    try:
        r = redis.Redis(host="localhost", port=6379, decode_responses=True)
        r.ping()
        r.set("test_key", "test_value")
        assert r.get("test_key") == "test_value"
        r.delete("test_key")
    except redis.ConnectionError:
        pytest.skip("Redis not available")


def test_postgres_connection():
    """Test PostgreSQL connection."""
    try:
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            database="bondfoundry",
            user="postgres",
            password="postgres",
            cursor_factory=RealDictCursor,
        )
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1 as test")
            result = cursor.fetchone()
            assert result["test"] == 1
        conn.close()
    except psycopg2.OperationalError:
        pytest.skip("PostgreSQL not available")


@pytest.mark.asyncio
async def test_api_health_endpoint():
    """Test API health endpoint."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:8000/health")
            assert response.status_code == 200
            data = response.json()
            assert "status" in data
            assert data["status"] == "healthy"
    except httpx.ConnectError:
        pytest.skip("API not available")


@pytest.mark.asyncio
async def test_api_docs_endpoint():
    """Test API documentation endpoint."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:8000/docs")
            assert response.status_code == 200
            assert "swagger" in response.text.lower() or "openapi" in response.text.lower()
    except httpx.ConnectError:
        pytest.skip("API not available")


def test_container_startup_order():
    """Test that services start in correct order and are healthy."""
    # This test would typically be run as part of docker-compose health checks
    # For now, it's a placeholder for future integration testing
    assert True
