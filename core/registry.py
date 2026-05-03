"""ServiceRegistry — registers modules, resolves dependencies, manages lifecycle."""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict, deque

from core.base_module import BaseModule

logger = logging.getLogger(__name__)


class ServiceRegistry:
    """
    Central service registry.

    Usage::

        registry = ServiceRegistry()
        registry.register(ConfigModule())
        registry.register(ClassifierModule())
        await registry.startup()          # topologically ordered setup
        ...
        await registry.shutdown()         # reverse-order teardown
    """

    def __init__(self) -> None:
        self._modules: dict[str, BaseModule] = {}

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------

    def register(self, module: BaseModule) -> None:
        """Add *module* to the registry.  Raises if the name is already taken."""
        if module.name in self._modules:
            raise ValueError(f"Module '{module.name}' is already registered.")
        self._modules[module.name] = module
        logger.debug("Registered module '%s'", module.name)

    # ------------------------------------------------------------------
    # Resolution
    # ------------------------------------------------------------------

    def resolve(self, name: str) -> BaseModule:
        """Return the module registered under *name*.  Raises KeyError if absent."""
        try:
            return self._modules[name]
        except KeyError:
            raise KeyError(
                f"Module '{name}' is not registered. "
                f"Available: {list(self._modules)}"
            ) from None

    # ------------------------------------------------------------------
    # Topological sort (Kahn's algorithm)
    # ------------------------------------------------------------------

    def _topological_order(self) -> list[BaseModule]:
        """Return modules sorted so every dependency comes before its dependant."""
        in_degree: dict[str, int] = {name: 0 for name in self._modules}
        dependants: dict[str, list[str]] = defaultdict(list)

        for name, module in self._modules.items():
            for dep in module.dependencies:
                if dep not in self._modules:
                    raise RuntimeError(
                        f"Module '{name}' declares dependency '{dep}' "
                        "which is not registered."
                    )
                in_degree[name] += 1
                dependants[dep].append(name)

        queue: deque[str] = deque(
            name for name, degree in in_degree.items() if degree == 0
        )
        order: list[BaseModule] = []

        while queue:
            name = queue.popleft()
            order.append(self._modules[name])
            for dependant in dependants[name]:
                in_degree[dependant] -= 1
                if in_degree[dependant] == 0:
                    queue.append(dependant)

        if len(order) != len(self._modules):
            cycle = [n for n, d in in_degree.items() if d > 0]
            raise RuntimeError(f"Circular dependency detected among modules: {cycle}")

        return order

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def startup(self) -> None:
        """Set up all modules in dependency order."""
        ordered = self._topological_order()
        logger.info("Starting up modules in order: %s", [m.name for m in ordered])
        for module in ordered:
            logger.debug("Setting up module '%s'", module.name)
            await module.setup(self)
            logger.info("Module '%s' is ready", module.name)

    async def run(self) -> None:
        """Gather all long-running module coroutines concurrently.

        Only modules that override ``run()`` are included — modules that
        inherit the no-op base implementation are skipped.
        """
        runners = [
            m.run() for m in self._modules.values() if type(m).run is not BaseModule.run
        ]
        if runners:
            logger.info(
                "Running long-lived modules: %s",
                [
                    m.name
                    for m in self._modules.values()
                    if type(m).run is not BaseModule.run
                ],
            )
            await asyncio.gather(*runners)

    async def shutdown(self) -> None:
        """Tear down all modules in reverse dependency order."""
        ordered = list(reversed(self._topological_order()))
        logger.info("Shutting down modules in order: %s", [m.name for m in ordered])
        for module in ordered:
            logger.debug("Tearing down module '%s'", module.name)
            await module.teardown()
            logger.info("Module '%s' stopped", module.name)
