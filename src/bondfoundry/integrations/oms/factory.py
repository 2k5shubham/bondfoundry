"""Factory for creating OMS adapters."""

import logging
from enum import Enum
from typing import Any

from .base import OrderAdapter
from .rest_adapter import RESTOrderAdapter
from .simulator import SimulatorOrderAdapter

logger = logging.getLogger(__name__)


class AdapterType(str, Enum):
    """Available OMS adapter types."""

    SIMULATOR = "simulator"
    REST = "rest"
    FIX = "fix"


def get_adapter(adapter_type: AdapterType | str, **kwargs: Any) -> OrderAdapter:
    """Create an OMS adapter instance.

    Args:
        adapter_type: Type of adapter to create
        **kwargs: Adapter-specific configuration

    Returns:
        Configured OrderAdapter instance

    Raises:
        ValueError: If adapter type is not recognized
        ImportError: If required dependencies are not installed

    Examples:
        # Create simulator for testing
        adapter = get_adapter("simulator")

        # Create REST adapter
        adapter = get_adapter("rest", base_url="https://api.broker.com")

        # Create FIX adapter
        adapter = get_adapter("fix", host="fix.broker.com", port=9876)
    """
    if isinstance(adapter_type, str):
        try:
            adapter_type = AdapterType(adapter_type.lower())
        except ValueError as err:
            raise ValueError(
                f"Unknown adapter type: {adapter_type}. "
                f"Available types: {[t.value for t in AdapterType]}"
            ) from err

    if adapter_type == AdapterType.SIMULATOR:
        return SimulatorOrderAdapter(**kwargs)

    elif adapter_type == AdapterType.REST:
        if "base_url" not in kwargs:
            raise ValueError("REST adapter requires 'base_url' parameter")
        return RESTOrderAdapter(**kwargs)

    elif adapter_type == AdapterType.FIX:
        # FIX adapter requires additional dependencies
        try:
            from .fix_adapter import FIXOrderAdapter

            return FIXOrderAdapter(**kwargs)
        except ImportError as err:
            raise ImportError(
                "FIX adapter requires quickfix library. "
                "Install with: pip install quickfix"
            ) from err

    raise ValueError(f"Unsupported adapter type: {adapter_type}")


def get_adapter_from_config(config: dict[str, Any]) -> OrderAdapter:
    """Create an OMS adapter from configuration dictionary.

    Args:
        config: Configuration with 'type' key and adapter-specific options

    Returns:
        Configured OrderAdapter instance

    Example:
        config = {
            "type": "rest",
            "base_url": "https://api.broker.com",
            "api_key": "secret",
        }
        adapter = get_adapter_from_config(config)
    """
    adapter_type = config.pop("type", "simulator")
    return get_adapter(adapter_type, **config)
