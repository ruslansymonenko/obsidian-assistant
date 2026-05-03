"""BaseModule — abstract base class every plugin module must inherit from."""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.registry import ServiceRegistry


class BaseModule(ABC):
    """
    Every module in the service registry must subclass BaseModule.

    Subclasses must declare:
      - ``name``         — unique string identifier used for registration / lookup.
      - ``dependencies`` — names of other modules that must be set up first.

    Lifecycle:
      setup(registry)   called once at startup in dependency order.
      teardown()        called once at shutdown in reverse order.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique module name used as the registry key."""

    @property
    def dependencies(self) -> list[str]:
        """Names of modules this module depends on.  Override to declare deps."""
        return []

    async def setup(self, registry: "ServiceRegistry") -> None:
        """Initialise the module.  Resolve dependencies via *registry*."""

    async def run(self) -> None:
        """Long-running coroutine.  Override for modules that run indefinitely."""

    async def teardown(self) -> None:
        """Release resources held by this module."""
