"""Tests for analyzer module."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from ai_shorttv.analyzer import _error_result, _parse_response, analyze_compliance


class TestParseResponse:
    """Test LLM response JSON parsing with fallback strategies."""

    def test_valid_json(self) -> None:
        data = {"scenes": [], "overall_risk": "low"}
        result = _parse_response(json.dumps(data))
        assert result["overall_risk"] == "low"

    def test_json_in_markdown_code_block(self) -> None:
        data = {"scenes": [], "overall_risk": "medium"}
        raw = f"```json\n{json.dumps(data)}\n```"
        result = _parse_response(raw)
        assert result["overall_risk"] == "medium"

    def test_json_in_plain_code_block(self) -> None:
        data = {"scenes": [], "overall_risk": "low"}
        raw = f"```\n{json.dumps(data)}\n```"
        result = _parse_response(raw)
        assert result["overall_risk"] == "low"

    def test_json_embedded_in_text(self) -> None:
        data = {"scenes": [], "overall_risk": "high"}
        raw = f"分析结果如下：\n{json.dumps(data)}\n以上是结果。"
        result = _parse_response(raw)
        assert result["overall_risk"] == "high"

    def test_completely_invalid_returns_error(self) -> None:
        result = _parse_response("这不是JSON也不是任何格式")
        assert result.get("error") is True
        assert "格式异常" in result.get("error_message", "")

    def test_invalid_json_in_code_block_returns_error(self) -> None:
        raw = "```json\n{invalid json}\n```"
        result = _parse_response(raw)
        assert result.get("error") is True

    def test_invalid_brace_match_returns_error(self) -> None:
        raw = "some text {not valid json} more text"
        result = _parse_response(raw)
        assert result.get("error") is True


class TestErrorResult:
    """Test error result dict builder."""

    def test_structure(self) -> None:
        result = _error_result("测试错误")
        assert result["error"] is True
        assert result["error_message"] == "测试错误"
        assert result["summary"] == "测试错误"
        assert result["scenes"] == []
        assert result["overall_risk"] == "low"
        assert result["risk_counts"] == {"high": 0, "medium": 0, "low": 0}


class TestAnalyzeCompliance:
    """Test the main analysis function with mocked API."""

    def _mock_response(self, content: str) -> MagicMock:
        choice = MagicMock()
        choice.message.content = content
        response = MagicMock()
        response.choices = [choice]
        return response

    @patch("ai_shorttv.analyzer.OpenAI")
    def test_successful_analysis(self, mock_openai_cls: MagicMock) -> None:
        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client

        api_result = {
            "scenes": [
                {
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
            ],
            "overall_risk": "high",
            "summary": "有风险",
            "risk_counts": {"high": 1, "medium": 0, "low": 0},
        }
        mock_client.chat.completions.create.return_value = (
            self._mock_response(json.dumps(api_result))
        )

        result = analyze_compliance("剧本内容")
        assert result["overall_risk"] == "high"
        assert len(result["scenes"]) == 1

    @patch("ai_shorttv.analyzer.OpenAI")
    def test_api_error_returns_error_result(
        self, mock_openai_cls: MagicMock
    ) -> None:
        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client
        mock_client.chat.completions.create.side_effect = Exception(
            "timeout error"
        )

        result = analyze_compliance("剧本内容")
        assert result.get("error") is True
        assert "超时" in result.get("error_message", "")

    @patch("ai_shorttv.analyzer.OpenAI")
    def test_auth_error(self, mock_openai_cls: MagicMock) -> None:
        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client
        mock_client.chat.completions.create.side_effect = Exception(
            "Invalid api_key"
        )

        result = analyze_compliance("剧本内容")
        assert result.get("error") is True
        assert "API密钥" in result.get("error_message", "")

    @patch("ai_shorttv.analyzer.OpenAI")
    def test_rate_limit_error(self, mock_openai_cls: MagicMock) -> None:
        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client
        mock_client.chat.completions.create.side_effect = Exception(
            "Rate limit exceeded"
        )

        result = analyze_compliance("剧本内容")
        assert result.get("error") is True
        assert "频率超限" in result.get("error_message", "")
