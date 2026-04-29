import os
from pathlib import Path

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

MAX_SCRIPT_CHARS = 50000
ANALYSIS_TIMEOUT = 60
MAX_RETRIES = 1

DATA_DIR = Path(__file__).parent / "data"
RULES_FILE = DATA_DIR / "rules.json"
HISTORY_DIR = DATA_DIR / "history"


def check_api_key() -> str | None:
    if not DEEPSEEK_API_KEY:
        return "DEEPSEEK_API_KEY 环境变量未设置。请运行: set DEEPSEEK_API_KEY=sk-xxx"
    return None
