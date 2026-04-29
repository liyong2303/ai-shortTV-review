"""Tests for prompts module."""

from __future__ import annotations

from ai_shorttv.prompts import (
    DEFAULT_RULES,
    build_scene_system_prompt,
    build_system_prompt,
    build_user_prompt,
)


class TestDefaultRules:
    """Test default rule definitions."""

    def test_eight_rules(self) -> None:
        assert len(DEFAULT_RULES) == 8

    def test_each_rule_has_required_keys(self) -> None:
        for rule in DEFAULT_RULES:
            assert "id" in rule
            assert "name" in rule
            assert "description" in rule


class TestBuildSystemPrompt:
    """Test system prompt generation."""

    def test_includes_rules(self) -> None:
        prompt = build_system_prompt()
        for rule in DEFAULT_RULES:
            assert rule["name"] in prompt

    def test_custom_rules(self) -> None:
        custom = [
            {"id": "test", "name": "自定义规则", "description": "测试规则"}
        ]
        prompt = build_system_prompt(custom)
        assert "自定义规则" in prompt
        assert "自定义规则：测试规则" in prompt

    def test_includes_json_format(self) -> None:
        prompt = build_system_prompt()
        assert "JSON" in prompt
        assert "overall_risk" in prompt


class TestBuildSceneSystemPrompt:
    """Test single-scene system prompt generation."""

    def test_includes_rules(self) -> None:
        prompt = build_scene_system_prompt()
        for rule in DEFAULT_RULES:
            assert rule["name"] in prompt

    def test_custom_rules(self) -> None:
        custom = [
            {"id": "test", "name": "自定义规则", "description": "测试规则"}
        ]
        prompt = build_scene_system_prompt(custom)
        assert "自定义规则" in prompt

    def test_includes_scene_format(self) -> None:
        prompt = build_scene_system_prompt()
        assert "JSON" in prompt
        assert "scene_number" in prompt
        assert "risks" in prompt

    def test_no_overall_risk(self) -> None:
        prompt = build_scene_system_prompt()
        assert "overall_risk" not in prompt


class TestBuildUserPrompt:
    """Test user prompt generation."""

    def test_includes_script(self) -> None:
        prompt = build_user_prompt("这是剧本内容")
        assert "这是剧本内容" in prompt
