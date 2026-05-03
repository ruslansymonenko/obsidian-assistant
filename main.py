import asyncio
import logging

from rich.panel import Panel
from rich.text import Text

from app_config import ACTIVE_MODULES
from constants.app import APP_NAME, LOG_LEVEL
from core.log_setup import console, setup_logging
from core.registry import ServiceRegistry


def _print_banner() -> None:
    """Display a startup banner in the terminal."""
    title = Text(APP_NAME.upper(), style="bold cyan")
    subtitle = Text("AI-powered message assistant", style="dim white")
    content = Text.assemble(title, "\n", subtitle, justify="center")
    console.print(Panel(content, border_style="cyan", padding=(1, 4)))


async def _run(registry: ServiceRegistry) -> None:
    """Set up all modules, then run all long-lived coroutines concurrently."""
    with console.status(
        "[bold cyan]Initialising modules…[/bold cyan]",
        spinner="dots",
        spinner_style="cyan",
    ):
        await registry.startup()

    console.rule("[bold green]All modules ready — running[/bold green]")

    try:
        await registry.run()
    finally:
        await registry.shutdown()


def main() -> None:
    setup_logging(level=LOG_LEVEL)
    _print_banner()

    registry = ServiceRegistry()
    for module in ACTIVE_MODULES:
        registry.register(module)

    try:
        asyncio.run(_run(registry))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
