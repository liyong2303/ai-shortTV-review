"""Tests for rules module."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from ai_shorttv.rules import (
    load_rules,
    rules_from_json,
    rules_to_json,
    save_rules,
    validate_rules_list,
    validate_single_rule,
)


class TestValidateSingleRule:
    """Test single rule validation."""

    def test_valid_rule(self) -> None:
        rule = {"id": "test", "name": "测试", "description": "描述"}
        assert validate_single_rule(rule) == []

    def test_missing_id(self) -> None:
        rule = {"name": "测试", "description": "描述"}
        errors = validate_single_rule(rule)
        assert any("id" in e for e in errors)

    def test_missing_name(self) -> None:
        rule = {"id": "test", "description": "描述"}
        errors = validate_single_rule(rule)
        assert any("name" in e for e in errors)

    def test_empty_name(self) -> None:
        rule = {"id": "test", "name": "  ", "description": "描述"}
        errors = validate_single_rule(rule)
        assert any("name" in e for e in errors)

    def test_non_dict_raises(self) -> None:
        errors = validate_single_rule("not a dict", 1)  # type: ignore[arg-type]
        assert any("对象格式" in e for e in errors)


class TestValidateRulesList:
    """Test rules list validation."""

    def test_valid_list(self) -> None:
        rules = [
            {"id": "a", "name": "A", "description": "desc"},
            {"id": "b", "name": "B", "description": "desc"},
        ]
        assert validate_rules_list(rules) == []

    def test_non_list_raises(self) -> None:
        errors = validate_rules_list("not a list")  # type: ignore[arg-type]
        assert any("列表格式" in e for e in errors)


class TestRulesFromJson:
    """Test JSON string parsing to rules."""

    def test_valid_json(self) -> None:
        json_str = json.dumps(
            [{"id": "a", "name": "A", "description": "desc"}]
        )
        rules, errors = rules_from_json(json_str)
        assert len(rules) == 1
        assert errors == []

    def test_invalid_json(self) -> None:
        rules, errors = rules_from_json("not json")
        assert rules == []
        assert len(errors) > 0

    def test_valid_json_but_invalid_rules(self) -> None:
        json_str = json.dumps([{"id": "a"}])
        rules, errors = rules_from_json(json_str)
        assert rules == []
        assert len(errors) > 0


class TestRulesToJson:
    """Test rules serialization to JSON."""

    def test_roundtrip(self) -> None:
        rules = [{"id": "a", "name": "A", "description": "desc"}]
        json_str = rules_to_json(rules)
        parsed = json.loads(json_str)
        assert parsed == rules

    def test_chinese_not_escaped(self) -> None:
        rules = [{"id": "a", "name": "价值观导向", "description": "描述"}]
        json_str = rules_to_json(rules)
        assert "价值观导向" in json_str


class TestSaveAndLoadRules:
    """Test rules persistence."""

    def test_save_and_load_roundtrip(self, tmp_path: Path) -> None:
        rules_file = tmp_path / "rules.json"
        with patch("ai_shorttv.rules.RULES_FILE", rules_file), patch(
            "ai_shorttv.rules.DATA_DIR", tmp_path
        ):
            rules = [
                {"id": "x", "name": "X", "description": "d"}
            ]
            errors = save_rules(rules)
            assert errors == []

            loaded = load_rules()
            assert len(loaded) == 1
            assert loaded[0]["id"] == "x"

    def test_save_invalid_rules_returns_errors(self) -> None:
        rules = [{"id": "x"}]
        errors = save_rules(rules)
        assert len(errors) > 0
