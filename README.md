# Obsidian Assistant

A Telegram bot that captures your raw notes and saves them as structured Markdown files directly into your Obsidian vault — powered by Google Gemini.

## Overview

Send a message to your Telegram bot and it will:

1. Forward the text to Gemini, which classifies it and extracts a title, type, tags, and a cleaned summary.
2. Append the structured note to a daily Markdown log inside your Obsidian vault (`obsidian_assistant/YYYY-MM-DD.md`).

**Supported note types:** `idea`, `task`, `note`, `quote`, `resource`

## Project Structure

```
obsidian-assistant/
├── main.py                  # Entry point
├── config.py                # Environment variable loading
├── requirements.txt
├── ai/
│   └── classifier.py        # Gemini API client + response parser
├── core/
│   ├── models.py            # Shared data models
│   ├── processor.py         # Orchestration pipeline
│   ├── vault_writer.py      # Markdown file writer
│   └── utils/
│       └── list_models.py   # Helper script to list available Gemini models
└── sources/
    ├── base.py              # Abstract base class for input sources
    └── telegram_source.py   # Telegram Bot adapter
```

## Requirements

- Python 3.11+
- A [Telegram Bot token](https://core.telegram.org/bots/tutorial)
- A [Google Gemini API key](https://aistudio.google.com/app/apikey)
- An existing Obsidian vault directory

## Installation

**1. Clone the repository**

```bash
git clone https://github.com/your-username/obsidian-assistant.git
cd obsidian-assistant
```

**2. Create and activate a virtual environment**

```bash
python -m venv .venv
source .venv/bin/activate   # macOS / Linux
.venv\Scripts\activate      # Windows
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure environment variables**

Create a `.env` file in the project root:

```dotenv
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
GEMINI_API_KEY=your_gemini_api_key
VAULT_PATH=/absolute/path/to/your/obsidian/vault
```

| Variable             | Required | Default   | Description                                     |
| -------------------- | -------- | --------- | ----------------------------------------------- |
| `TELEGRAM_BOT_TOKEN` | Yes      | —         | Token from [@BotFather](https://t.me/BotFather) |
| `GEMINI_API_KEY`     | Yes      | —         | API key from Google AI Studio                   |
| `VAULT_PATH`         | No       | `./vault` | Path to your Obsidian vault root                |

## Running the Application

```bash
python main.py
```

The bot will start polling for messages. Send any text to your Telegram bot and it will be saved to your vault under `obsidian_assistant/YYYY-MM-DD.md`.

Press `Ctrl+C` to stop.

## Notes Output Format

Each captured note is appended to a daily file:

```
# 2025-05-02

14:35 — Use spaced repetition for vocabulary
type: idea | tags: #learning, #memory, #vocabulary
Try using spaced repetition software like Anki to memorise new words.
```
