# core/registry.py

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Generic, Optional, TypeVar

from .logger import LoggerManager

T = TypeVar("T")


@dataclass
class Registry(Generic[T]):
    """
    Generic registry for ForgeCode components.

    Used for:
    - tools
    - agents
    - models
    - plugins
    """

    name: str
    _items: Dict[str, T] = field(default_factory=dict)

    def register(self, key: str, item: T, overwrite: bool = False) -> None:
        """
        Register an item under a given key.

        Raises if key exists and overwrite=False.
        """
        logger = LoggerManager.get_logger(__name__)
        if key in self._items and not overwrite:
            logger.warning(f"⚠️ [Registry:{self.name}] Key '{key}' already registered, skipping.")
            return
        self._items[key] = item
        logger.debug(f"[Registry:{self.name}] 🔧 Registered '{key}'.")

    def get(self, key: str) -> Optional[T]:
        """Retrieve an item by key, or None if not found."""
        return self._items.get(key)

    def require(self, key: str) -> T:
        """Retrieve an item by key, raising if missing."""
        if key not in self._items:
            raise KeyError(f"[Registry:{self.name}] No item registered under key '{key}'.")
        return self._items[key]

    def unregister(self, key: str) -> None:
        """Remove an item from the registry."""
        self._items.pop(key, None)

    def list_keys(self) -> list[str]:
        """List all registered keys."""
        return list(self._items.keys())

    def clear(self) -> None:
        """Clear all registered items."""
        self._items.clear()


# Global registries
tool_registry: Registry[Any] = Registry(name="tools")
agent_registry: Registry[Any] = Registry(name="agents")
model_registry: Registry[Any] = Registry(name="models")
plugin_registry: Registry[Any] = Registry(name="plugins")
