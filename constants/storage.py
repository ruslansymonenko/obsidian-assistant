"""Storage / file-system constants."""

# Sub-folder created inside the configured output path that holds daily logs
NOTES_SUBFOLDER: str = "ai_assistant"

# Default root path when VAULT_PATH / OUTPUT_PATH env var is not set
DEFAULT_OUTPUT_PATH: str = "./notes"

# strftime format strings
DATE_FORMAT: str = "%Y-%m-%d"
TIME_FORMAT: str = "%H:%M"
