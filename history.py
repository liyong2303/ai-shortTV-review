from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from loguru import logger

from config import HISTORY_DIR


def save_analysis(
    filename: str,
    result: dict,
    rules: list[dict] | None = None,
) -> str:
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    history_id = f"{timestamp}_{Path(filename).stem}"
    filepath = HISTORY_DIR / f"{history_id}.json"

    record = {
        "id": history_id,
        "filename": filename,
        "timestamp": datetime.now().isoformat(),
        "result": result,
        "rules": rules,
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)

    logger.info("分析记录已保存: {}", history_id)
    return history_id


def list_history() -> list[dict]:
    if not HISTORY_DIR.exists():
        return []

    entries: list[dict] = []
    for filepath in sorted(HISTORY_DIR.glob("*.json"), reverse=True):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                record = json.load(f)
            entries.append({
                "id": record.get("id", filepath.stem),
                "filename": record.get("filename", "未知"),
                "timestamp": record.get("timestamp", ""),
                "overall_risk": record.get("result", {}).get("overall_risk", "unknown"),
                "summary": record.get("result", {}).get("summary", "")[:80],
            })
        except Exception as e:
            logger.warning("读取历史记录失败: {} - {}", filepath.name, e)

    return entries


def load_analysis(history_id: str) -> dict | None:
    filepath = HISTORY_DIR / f"{history_id}.json"
    if not filepath.exists():
        return None

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error("加载历史记录失败: {} - {}", history_id, e)
        return None


def history_choices() -> list[tuple[str, str]]:
    entries = list_history()
    return [
        (f"{e['filename']} ({e['timestamp'][:19]}) - {e['overall_risk']}", e["id"])
        for e in entries
    ]
