import sys
from pathlib import Path

from google import genai

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config import load_settings


def list_available_models() -> None:
    settings = load_settings()
    client = genai.Client(api_key=settings.gemini_api_key)

    for model in client.models.list():
        print(model.name)


if __name__ == "__main__":
    list_available_models()