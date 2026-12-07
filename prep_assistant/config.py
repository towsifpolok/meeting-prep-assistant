"""Central settings. Values can be overridden with environment variables or a .env file."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
CLIENTS_DIR = Path(os.getenv("CLIENTS_DIR", ROOT / "data" / "clients"))
KB_DIR = Path(os.getenv("KB_DIR", ROOT / "data" / "knowledge_base"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", ROOT / "briefs"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
LLM_TIMEOUT_SECONDS = int(os.getenv("LLM_TIMEOUT_SECONDS", "30"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "2"))

# Search results scoring below this are treated as "no relevant policy found".
MIN_SEARCH_SCORE = float(os.getenv("MIN_SEARCH_SCORE", "0.05"))
