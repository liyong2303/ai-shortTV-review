"""Tests for history module."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from ai_shorttv.history import history_choices, list_history, load_analysis, save_analysis


class TestSaveAnalysis:
    """Test analysis record saving."""

    def test_save_creates_file(self, tmp_path: Path) -> None:
        history_dir = tmp_path / "history"
        with patch("ai_shorttv.history.HISTORY_DIR", history_dir):
            result = {
                "overall_risk": "high",
                "summary": "test",
                "risk_counts": {"high": 1, "medium": 0, "low": 0},
                "scenes": [],
            }
            history_id = save_analysis("test.txt", result)
            assert history_id.startswith("20")  # timestamp prefix
            assert (history_dir / f"{history_id}.json").exists()

    def test_save_includes_rules(self, tmp_path: Path) -> None:
        history_dir = tmp_path / "history"
        with patch("ai_shorttv.history.HISTORY_DIR", history_dir):
            rules = [{"id": "test", "name": "Test", "description": "d"}]
            result = {"overall_risk": "low", "summary": "", "scenes": []}
            history_id = save_analysis("test.txt", result, rules=rules)

            filepath = history_dir / f"{history_id}.json"
            record = json.loads(filepath.read_text(encoding="utf-8"))
            assert record["rules"] == rules


class TestListHistory:
    """Test history record listing."""

    def test_empty_dir_returns_empty(self, tmp_path: Path) -> None:
        with patch("ai_shorttv.history.HISTORY_DIR", tmp_path / "nonexist"):
            assert list_history() == []

    def test_lists_records_newest_first(self, tmp_path: Path) -> None:
        history_dir = tmp_path / "history"
        history_dir.mkdir()
        for name in ["a.json", "b.json", "c.json"]:
            (history_dir / name).write_text(
                json.dumps(
                    {
                        "id": name,
                        "filename": name,
                        "timestamp": "2026-01-01T00:00:00",
                        "result": {
                            "overall_risk": "low",
                            "summary": "test",
                        },
                    }
                ),
                encoding="utf-8",
            )
        with patch("ai_shorttv.history.HISTORY_DIR", history_dir):
            entries = list_history()
            assert len(entries) == 3


class TestLoadAnalysis:
    """Test single record loading."""

    def test_load_existing(self, tmp_path: Path) -> None:
        history_dir = tmp_path / "history"
        history_dir.mkdir()
        record = {
            "id": "test_id",
            "filename": "test.txt",
            "result": {"overall_risk": "low"},
        }
        (history_dir / "test_id.json").write_text(
            json.dumps(record), encoding="utf-8"
        )
        with patch("ai_shorttv.history.HISTORY_DIR", history_dir):
            loaded = load_analysis("test_id")
            assert loaded is not None
            assert loaded["id"] == "test_id"

    def test_load_nonexistent_returns_none(self, tmp_path: Path) -> None:
        with patch("ai_shorttv.history.HISTORY_DIR", tmp_path):
            assert load_analysis("nonexistent") is None


class TestHistoryChoices:
    """Test dropdown choices generation."""

    def test_formats_choices(self, tmp_path: Path) -> None:
        history_dir = tmp_path / "history"
        history_dir.mkdir()
        record = {
            "id": "20260429_test",
            "filename": "test.txt",
            "timestamp": "2026-04-29T10:00:00",
            "result": {"overall_risk": "high", "summary": "test"},
        }
        (history_dir / "20260429_test.json").write_text(
            json.dumps(record), encoding="utf-8"
        )
        with patch("ai_shorttv.history.HISTORY_DIR", history_dir):
            choices = history_choices()
            assert len(choices) == 1
            label, hid = choices[0]
            assert "test.txt" in label
            assert "high" in label
            assert hid == "20260429_test"
