"""Tests for scene cache functions in history module."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from ai_shorttv.history import (
    _content_hash,
    load_scene_cache,
    save_scene_cache,
)


class TestContentHash:
    """Test content hash computation."""

    def test_deterministic(self) -> None:
        content = "第一场 大街上"
        rules = ["values", "violence"]
        h1 = _content_hash(content, rules)
        h2 = _content_hash(content, rules)
        assert h1 == h2

    def test_different_content_different_hash(self) -> None:
        rules = ["values"]
        h1 = _content_hash("场景一", rules)
        h2 = _content_hash("场景二", rules)
        assert h1 != h2

    def test_different_rules_different_hash(self) -> None:
        content = "场景内容"
        h1 = _content_hash(content, ["values"])
        h2 = _content_hash(content, ["violence"])
        assert h1 != h2

    def test_rule_order_does_not_matter(self) -> None:
        content = "场景内容"
        h1 = _content_hash(content, ["values", "violence"])
        h2 = _content_hash(content, ["violence", "values"])
        assert h1 == h2

    def test_hash_is_hex_string(self) -> None:
        h = _content_hash("test", ["values"])
        assert len(h) == 32
        assert all(c in "0123456789abcdef" for c in h)


class TestSaveSceneCache:
    """Test scene cache saving."""

    def test_creates_file(self, tmp_path: Path) -> None:
        cache_dir = tmp_path / "cache"
        with patch("ai_shorttv.history.CACHE_DIR", cache_dir):
            result = {"scene_number": 1, "risks": []}
            save_scene_cache("场景内容", ["values"], result)

            files = list(cache_dir.glob("*.json"))
            assert len(files) == 1

    def test_file_contains_expected_fields(
        self, tmp_path: Path
    ) -> None:
        cache_dir = tmp_path / "cache"
        with patch("ai_shorttv.history.CACHE_DIR", cache_dir):
            result = {"scene_number": 1, "risks": []}
            save_scene_cache("场景内容", ["values"], result)

            files = list(cache_dir.glob("*.json"))
            record = json.loads(
                files[0].read_text(encoding="utf-8")
            )
            assert record["result"] == result
            assert record["rule_ids"] == ["values"]
            assert record["content_preview"] == "场景内容"
            assert "timestamp" in record


class TestLoadSceneCache:
    """Test scene cache loading."""

    def test_save_and_load_roundtrip(
        self, tmp_path: Path
    ) -> None:
        cache_dir = tmp_path / "cache"
        with patch("ai_shorttv.history.CACHE_DIR", cache_dir):
            result = {
                "scene_number": 1,
                "risks": [
                    {
                        "type": "暴力",
                        "level": "high",
                        "content": "暴力台词",
                        "regulation": "标准",
                        "suggestion": "删除",
                    }
                ],
            }
            save_scene_cache("场景内容", ["values", "violence"], result)
            loaded = load_scene_cache(
                "场景内容", ["values", "violence"]
            )
            assert loaded is not None
            assert loaded["scene_number"] == 1
            assert len(loaded["risks"]) == 1

    def test_load_nonexistent_returns_none(
        self, tmp_path: Path
    ) -> None:
        with patch("ai_shorttv.history.CACHE_DIR", tmp_path / "nope"):
            loaded = load_scene_cache("不存在", ["values"])
            assert loaded is None

    def test_same_content_same_rules_hits_cache(
        self, tmp_path: Path
    ) -> None:
        cache_dir = tmp_path / "cache"
        with patch("ai_shorttv.history.CACHE_DIR", cache_dir):
            result = {"scene_number": 1, "risks": []}
            save_scene_cache("内容A", ["values"], result)

            loaded = load_scene_cache("内容A", ["values"])
            assert loaded is not None

    def test_same_content_different_rules_misses_cache(
        self, tmp_path: Path
    ) -> None:
        cache_dir = tmp_path / "cache"
        with patch("ai_shorttv.history.CACHE_DIR", cache_dir):
            result = {"scene_number": 1, "risks": []}
            save_scene_cache("内容A", ["values"], result)

            loaded = load_scene_cache("内容A", ["violence"])
            assert loaded is None

    def test_different_content_misses_cache(
        self, tmp_path: Path
    ) -> None:
        cache_dir = tmp_path / "cache"
        with patch("ai_shorttv.history.CACHE_DIR", cache_dir):
            result = {"scene_number": 1, "risks": []}
            save_scene_cache("内容A", ["values"], result)

            loaded = load_scene_cache("内容B", ["values"])
            assert loaded is None
