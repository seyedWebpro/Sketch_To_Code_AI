import os
from pathlib import Path
from dotenv import load_dotenv

# Base directory of the project
BASE_DIR = Path(__file__).resolve().parent

# Load environment variables from .env file if it exists
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)

# Gemini API Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

# Server Configuration
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8080"))

# Static and Template Directories
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
UPLOADS_DIR = BASE_DIR / "uploads"
UPLOADS_DIR.mkdir(exist_ok=True)

def get_api_key() -> str:
    """Returns the current API key, stripped of whitespace and quotes."""
    key = os.getenv("GEMINI_API_KEY", GEMINI_API_KEY)
    if not key and ENV_PATH.exists():
        load_dotenv(dotenv_path=ENV_PATH, override=True)
        key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        return ""
    return key.strip().strip('"').strip("'")

def save_api_key(api_key: str) -> None:
    """Saves or updates the GEMINI_API_KEY in the local .env file."""
    global GEMINI_API_KEY
    GEMINI_API_KEY = api_key.strip().strip('"').strip("'")
    os.environ["GEMINI_API_KEY"] = GEMINI_API_KEY
    
    lines = []
    key_found = False
    if ENV_PATH.exists():
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("GEMINI_API_KEY="):
                    lines.append(f"GEMINI_API_KEY={GEMINI_API_KEY}\n")
                    key_found = True
                else:
                    lines.append(line)
    if not key_found:
        lines.append(f"GEMINI_API_KEY={GEMINI_API_KEY}\n")
        
    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.writelines(lines)
