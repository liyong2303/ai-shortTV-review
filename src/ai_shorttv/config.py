from __future__ import annotations

import os
from pathlib import Path

DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL: str = os.getenv(
    "DEEPSEEK_BASE_URL", "https://api.deepseek.com"
)
DEEPSEEK_MODEL: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

MAX_SCRIPT_CHARS: int = 50000
MAX_SCENE_CHARS: int = 30000
ANALYSIS_TIMEOUT: int = 60
SCENE_ANALYSIS_TIMEOUT: int = 30
MAX_RETRIES: int = 1

DATA_DIR: Path = Path(__file__).resolve().parent.parent.parent / "data"
RULES_FILE: Path = DATA_DIR / "rules.json"
HISTORY_DIR: Path = DATA_DIR / "history"
CACHE_DIR: Path = DATA_DIR / "cache"


def check_api_key() -> str | None:
    """Check if DEEPSEEK_API_KEY is configured.

    Returns:
        Error message if key is missing, None if configured.
    """
    if not DEEPSEEK_API_KEY:
        return "DEEPSEEK_API_KEY 环境变量未设置。请运行: set DEEPSEEK_API_KEY=sk-xxx"
    return None
