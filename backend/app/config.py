"""Application configuration and runtime settings for PersonaScript AI."""

from pathlib import Path
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "personascript.db"

DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


class LLMSettings(BaseModel):
    provider: str = "demo"  # "demo", "openai", "gemini", "ollama"
    api_key: str = ""
    model: str = ""
    ollama_url: str = "http://localhost:11434"


DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "gemini": "gemini-2.0-flash",
    "ollama": "llama3.2",
    "demo": "local-style-engine",
}
