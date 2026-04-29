from __future__ import annotations

import json
from pathlib import Path

from loguru import logger

from ai_shorttv.config import DATA_DIR, RULES_FILE
from ai_shorttv.prompts import DEFAULT_RULES


def load_rules() -> list[dict]:
    """Load compliance rules from JSON file, falling back to defaults.

    Returns:
        List of rule dicts with id, name, description keys.
    """
    if RULES_FILE.exists():
        try:
            with open(RULES_FILE, "r", encoding="utf-8") as f:
                rules = json.load(f)
            if _validate_rules(rules):
                return rules
            logger.warning("规则文件格式异常，使用默认规则")
        except Exception as e:
            logger.warning("读取规则文件失败: {}，使用默认规则", e)

    return list(DEFAULT_RULES)


def save_rules(rules: list[dict]) -> list[str]:
    """Validate and persist rules to JSON file.

    Args:
        rules: List of rule dicts to save.

    Returns:
        Empty list on success, list of error strings on validation failure.
    """
    errors = validate_rules_list(rules)
    if errors:
        return errors

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(RULES_FILE, "w", encoding="utf-8") as f:
        json.dump(rules, f, ensure_ascii=False, indent=2)

    return []


def validate_rules_list(rules: list[dict]) -> list[str]:
    """Validate a list of rule dicts.

    Args:
        rules: List of rule dicts to validate.

    Returns:
        List of error strings. Empty if all rules are valid.
    """
    errors: list[str] = []
    if not isinstance(rules, list):
        return ["规则必须是列表格式"]

    for i, rule in enumerate(rules):
        errs = validate_single_rule(rule, i + 1)
        errors.extend(errs)

    return errors


def validate_single_rule(rule: dict, index: int = 0) -> list[str]:
    """Validate a single rule dict has required fields.

    Args:
        rule: Rule dict to validate.
        index: Rule position number for error messages.

    Returns:
        List of error strings for missing or invalid fields.
    """
    errors: list[str] = []
    if not isinstance(rule, dict):
        return [f"规则#{index}: 必须是对象格式"]

    for field_name in ("id", "name", "description"):
        if field_name not in rule:
            errors.append(f"规则#{index}: 缺少必填字段 '{field_name}'")
        elif not isinstance(rule[field_name], str) or not rule[
            field_name
        ].strip():
            errors.append(f"规则#{index}: 字段 '{field_name}' 不能为空")

    return errors


def _validate_rules(rules: list[dict]) -> bool:
    """Check if all rules pass validation."""
    return len(validate_rules_list(rules)) == 0


def rules_to_json(rules: list[dict]) -> str:
    """Serialize rules list to formatted JSON string."""
    return json.dumps(rules, ensure_ascii=False, indent=2)


def rules_from_json(
    json_str: str,
) -> tuple[list[dict], list[str]]:
    """Parse and validate rules from a JSON string.

    Args:
        json_str: JSON string to parse.

    Returns:
        Tuple of (parsed rules, error messages). Rules list is empty on error.
    """
    try:
        rules = json.loads(json_str)
    except json.JSONDecodeError as e:
        return [], [f"JSON格式错误: {e}"]

    errors = validate_rules_list(rules)
    if errors:
        return [], errors

    return rules, []
