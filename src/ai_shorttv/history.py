from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

from loguru import logger

from ai_shorttv.config import CACHE_DIR, HISTORY_DIR


def save_analysis(
    filename: str,
    result: dict,
    rules: list[dict] | None = None,
) -> str:
    """Save an analysis result to a JSON file in history directory.

    Args:
        filename: Original script filename.
        result: Analysis result dict from the analyzer.
        rules: Rules used for this analysis.

    Returns:
        History ID string (timestamp + filename stem).
    """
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
    """List all history records, newest first.

    Returns:
        List of history entry dicts with id, filename, timestamp,
        overall_risk, and summary fields.
    """
    if not HISTORY_DIR.exists():
        return []

    entries: list[dict] = []
    for filepath in sorted(HISTORY_DIR.glob("*.json"), reverse=True):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                record = json.load(f)
            entries.append(
                {
                    "id": record.get("id", filepath.stem),
                    "filename": record.get("filename", "未知"),
                    "timestamp": record.get("timestamp", ""),
                    "overall_risk": record.get("result", {}).get(
                        "overall_risk", "unknown"
                    ),
                    "summary": record.get("result", {})
                    .get("summary", "")[:80],
                }
            )
        except Exception as e:
            logger.warning(
                "读取历史记录失败: {} - {}", filepath.name, e
            )

    return entries


def load_analysis(history_id: str) -> dict | None:
    """Load a history record by ID.

    Args:
        history_id: History record identifier.

    Returns:
        Full record dict, or None if not found or parse error.
    """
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
    """Build dropdown choices for history selection UI.

    Returns:
        List of (display_label, history_id) tuples.
    """
    entries = list_history()
    return [
        (
            f"{e['filename']} ({e['timestamp'][:19]}) - {e['overall_risk']}",
            e["id"],
        )
        for e in entries
    ]


def _content_hash(scene_content: str, rule_ids: list[str]) -> str:
    """Compute MD5 hash of scene content + sorted rule IDs for cache key.

    Args:
        scene_content: Text content of the scene.
        rule_ids: List of rule ID strings.

    Returns:
        Hex digest string.
    """
    key = scene_content + "|" + ",".join(sorted(rule_ids))
    return hashlib.md5(key.encode("utf-8")).hexdigest()


def save_scene_cache(
    scene_content: str,
    rule_ids: list[str],
    result: dict,
) -> None:
    """Cache a scene analysis result keyed by content hash.

    Args:
        scene_content: Text content of the scene.
        rule_ids: List of rule ID strings used for analysis.
        result: Scene analysis result dict.
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    content_hash = _content_hash(scene_content, rule_ids)
    filepath = CACHE_DIR / f"{content_hash}.json"

    record = {
        "hash": content_hash,
        "content_preview": scene_content[:100],
        "rule_ids": rule_ids,
        "result": result,
        "timestamp": datetime.now().isoformat(),
    }

    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)
        logger.debug("场景缓存已保存: {}", content_hash[:8])
    except Exception as e:
        logger.warning("场景缓存保存失败: {}", e)


def load_scene_cache(
    scene_content: str,
    rule_ids: list[str],
) -> dict | None:
    """Look up cached scene result by content hash.

    Args:
        scene_content: Text content of the scene.
        rule_ids: List of rule ID strings used for analysis.

    Returns:
        Cached result dict, or None if not found or parse error.
    """
    content_hash = _content_hash(scene_content, rule_ids)
    filepath = CACHE_DIR / f"{content_hash}.json"

    if not filepath.exists():
        return None

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            record = json.load(f)
        return record.get("result")
    except Exception as e:
        logger.warning("场景缓存加载失败: {} - {}", content_hash[:8], e)
        return None
