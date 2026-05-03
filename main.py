import asyncio
import logging

from app_config import ACTIVE_MODULES
from constants.app import LOG_FORMAT, LOG_LEVEL
from core.registry import ServiceRegistry
from modules.source.base import AbstractSource

logging.basicConfig(level=LOG_LEVEL, format=LOG_FORMAT)


def main() -> None:
    registry = ServiceRegistry()
    for module in ACTIVE_MODULES:
        registry.register(module)

    asyncio.run(registry.startup())

    source: AbstractSource = registry.resolve("source") 
    source.start()


if __name__ == "__main__":
    main()
