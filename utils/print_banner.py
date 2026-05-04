from rich.panel import Panel
from rich.text import Text

from constants.app import APP_NAME
from core.log_setup import console


def print_banner() -> None:
    """Display an app banner in the terminal."""
    title = Text(APP_NAME.upper(), style="bold cyan")
    subtitle = Text("AI-powered message assistant", style="dim white")
    content = Text.assemble(title, "\n", subtitle, justify="center")
    console.print(Panel(content, border_style="cyan", padding=(1, 4)))
