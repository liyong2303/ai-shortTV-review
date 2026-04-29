"""Tests for app formatting functions."""

from __future__ import annotations

from ai_shorttv.app import _empty_inline, _format_inline, _format_summary


class TestFormatInline:
    """Test inline annotation formatting."""

    def test_error_result(self) -> None:
        result = {"error": True, "error_message": "API失败"}
        annotations = _format_inline(result, "剧本文本")
        assert len(annotations) == 1
        assert annotations[0][0] == "API失败"

    def test_no_risks(self) -> None:
        result = {
            "scenes": [{"scene_number": 1, "risks": []}],
            "overall_risk": "low",
        }
        annotations = _format_inline(result, "安全内容")
        assert annotations == [("安全内容", None)]

    def test_highlights_risk_content(self) -> None:
        result = {
            "scenes": [
                {
                    "scene_number": 1,
                    "risks": [
                        {
                            "content": "风险台词",
                            "level": "high",
                            "type": "暴力",
                            "regulation": "标准",
                            "suggestion": "修改",
                        }
                    ],
                }
            ],
            "overall_risk": "high",
        }
        script = "前面内容风险台词后面内容"
        annotations = _format_inline(result, script)
        risk_items = [a for a in annotations if a[1] is not None]
        assert len(risk_items) == 1
        assert risk_items[0] == ("风险台词", "high")

    def test_multiple_risks(self) -> None:
        result = {
            "scenes": [
                {
                    "scene_number": 1,
                    "risks": [
                        {
                            "content": "高风险",
                            "level": "high",
                            "type": "暴力",
                            "regulation": "标准",
                            "suggestion": "修改",
                        },
                        {
                            "content": "中风险",
                            "level": "medium",
                            "type": "迷信",
                            "regulation": "标准",
                            "suggestion": "修改",
                        },
                    ],
                }
            ],
            "overall_risk": "high",
        }
        script = "高风险和中风险"
        annotations = _format_inline(result, script)
        risk_items = [a for a in annotations if a[1] is not None]
        assert len(risk_items) == 2


class TestFormatSummary:
    """Test Markdown summary formatting."""

    def test_error_result(self) -> None:
        result = {"error": True, "error_message": "失败"}
        md = _format_summary(result, "test.txt")
        assert "❌" in md
        assert "失败" in md

    def test_includes_filename(self) -> None:
        result = {
            "overall_risk": "low",
            "risk_counts": {"high": 0, "medium": 0, "low": 5},
            "summary": "无问题",
            "scenes": [],
        }
        md = _format_summary(result, "测试剧本.txt")
        assert "测试剧本.txt" in md

    def test_includes_risk_counts(self) -> None:
        result = {
            "overall_risk": "high",
            "risk_counts": {"high": 2, "medium": 3, "low": 1},
            "summary": "有风险",
            "scenes": [],
        }
        md = _format_summary(result, "test.txt")
        assert "2" in md  # high count

    def test_scene_details(self) -> None:
        result = {
            "overall_risk": "high",
            "risk_counts": {"high": 1, "medium": 0, "low": 0},
            "summary": "有风险",
            "scenes": [
                {
                    "scene_number": 1,
                    "risks": [
                        {
                            "type": "暴力",
                            "level": "high",
                            "content": "暴力台词",
                            "regulation": "标准A",
                            "suggestion": "删除",
                        }
                    ],
                }
            ],
        }
        md = _format_summary(result, "test.txt")
        assert "第1场" in md
        assert "暴力" in md
        assert "标准A" in md


class TestEmptyInline:
    """Test empty inline helper."""

    def test_returns_single_empty(self) -> None:
        result = _empty_inline()
        assert result == [("", None)]
