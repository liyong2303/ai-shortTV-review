"""Tests for exporter module."""

from __future__ import annotations

from pathlib import Path

from ai_shorttv.exporter import export_pdf, export_word


def _sample_result() -> dict:
    return {
        "scenes": [
            {
                "scene_number": 1,
                "risks": [
                    {
                        "type": "暴力",
                        "level": "high",
                        "content": "暴力台词",
                        "regulation": "违反暴力审查标准",
                        "suggestion": "删除暴力描写",
                    }
                ],
            },
            {
                "scene_number": 2,
                "risks": [
                    {
                        "type": "迷信",
                        "level": "medium",
                        "content": "迷信台词",
                        "regulation": "违反封建迷信审查标准",
                        "suggestion": "修改相关表述",
                    }
                ],
            },
            {
                "scene_number": 3,
                "risks": [],
            },
        ],
        "overall_risk": "high",
        "summary": "发现1个高风险、1个中风险",
        "risk_counts": {"high": 1, "medium": 1, "low": 0},
    }


class TestExportPdf:
    """Test PDF export."""

    def test_creates_file(self) -> None:
        result = _sample_result()
        path = export_pdf(result, "测试剧本.txt")
        assert Path(path).exists()
        assert path.endswith(".pdf")
        assert Path(path).stat().st_size > 0
        Path(path).unlink(missing_ok=True)

    def test_error_result_creates_minimal_pdf(self) -> None:
        result = {"error": True, "error_message": "分析失败", "scenes": []}
        path = export_pdf(result, "错误.txt")
        assert Path(path).exists()
        Path(path).unlink(missing_ok=True)


class TestExportWord:
    """Test Word export."""

    def test_creates_file(self) -> None:
        result = _sample_result()
        path = export_word(result, "测试剧本.txt")
        assert Path(path).exists()
        assert path.endswith(".docx")
        assert Path(path).stat().st_size > 0
        Path(path).unlink(missing_ok=True)

    def test_error_result_creates_minimal_docx(self) -> None:
        result = {"error": True, "error_message": "分析失败", "scenes": []}
        path = export_word(result, "错误.txt")
        assert Path(path).exists()
        Path(path).unlink(missing_ok=True)
