"""Dramatiq worker entry point."""

import dramatiq
from dramatiq.brokers.redis import RedisBroker

# Configure Redis broker
redis_broker = RedisBroker(host="localhost", port=6379)
dramatiq.set_broker(redis_broker)


@dramatiq.actor
def health_check_task() -> str:
    """Basic health check task for worker testing."""
    return "Worker is healthy"


if __name__ == "__main__":
    # This allows running worker with: python -m dramatiq bondfoundry.workers
    pass
