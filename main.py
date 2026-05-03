import asyncio
import logging

from rich.panel import Panel
from rich.text import Text

from app_config import ACTIVE_MODULES
from constants.app import APP_NAME, LOG_LEVEL
from core.log_setup import console, setup_logging
from core.registry import ServiceRegistry
from modules.source.base import AbstractSource


def _print_banner() -> None:
    """Display a startup banner in the terminal."""
    title = Text(APP_NAME.upper(), style="bold cyan")
    subtitle = Text("AI-powered message assistant", style="dim white")
    content = Text.assemble(title, "\n", subtitle, justify="center")
    console.print(Panel(content, border_style="cyan", padding=(1, 4)))


async def _startup(registry: ServiceRegistry) -> None:
    """Run registry startup wrapped in a Rich status spinner."""
    with console.status(
        "[bold cyan]Initialising modules…[/bold cyan]",
        spinner="dots",
        spinner_style="cyan",
    ):
        await registry.startup()


def main() -> None:
    setup_logging(level=LOG_LEVEL)
    _print_banner()

    registry = ServiceRegistry()
    for module in ACTIVE_MODULES:
        registry.register(module)

    asyncio.run(_startup(registry))

    console.rule("[bold green]All modules ready — starting source[/bold green]")

    source: AbstractSource = registry.resolve("source")
    source.start()


if __name__ == "__main__":
    main()
