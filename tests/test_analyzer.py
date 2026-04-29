"""Tests for analyzer module."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from ai_shorttv.analyzer import (
    _classify_error,
    _error_result,
    _parse_response,
    _scene_error_result,
    analyze_compliance,
    analyze_scene,
    merge_scene_results,
)
from ai_shorttv.parser import Scene, Script


class TestParseResponse:
    """Test LLM response JSON parsing with fallback strategies."""

    def test_valid_json(self) -> None:
        data = {"scene_number": 1, "risks": []}
        result = _parse_response(json.dumps(data))
        assert result["scene_number"] == 1

    def test_json_in_markdown_code_block(self) -> None:
        data = {"scene_number": 1, "risks": []}
        raw = f"```json\n{json.dumps(data)}\n```"
        result = _parse_response(raw)
        assert result["scene_number"] == 1

    def test_json_in_plain_code_block(self) -> None:
        data = {"scene_number": 1, "risks": []}
        raw = f"```\n{json.dumps(data)}\n```"
        result = _parse_response(raw)
        assert result["scene_number"] == 1

    def test_json_embedded_in_text(self) -> None:
        data = {"scene_number": 1, "risks": []}
        raw = f"分析结果如下：\n{json.dumps(data)}\n以上是结果。"
        result = _parse_response(raw)
        assert result["scene_number"] == 1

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


class TestSceneErrorResult:
    """Test scene-level error result builder."""

    def test_structure(self) -> None:
        result = _scene_error_result(3, "超时")
        assert result["scene_number"] == 3
        assert result["risks"] == []
        assert result["error"] is True
        assert "超时" in result["error_message"]


class TestClassifyError:
    """Test API error classification."""

    def test_timeout(self) -> None:
        assert "超时" in _classify_error(Exception("timeout error"))

    def test_auth(self) -> None:
        assert "API密钥" in _classify_error(Exception("Invalid api_key"))

    def test_rate_limit(self) -> None:
        assert "频率超限" in _classify_error(Exception("Rate limit exceeded"))

    def test_unknown(self) -> None:
        assert "失败" in _classify_error(Exception("something else"))

    def test_none(self) -> None:
        assert "失败" in _classify_error(None)


class TestMergeSceneResults:
    """Test merging per-scene results into full report."""

    def test_single_scene_no_risks(self) -> None:
        scene_results = [{"scene_number": 1, "risks": []}]
        merged = merge_scene_results(scene_results, 1)
        assert merged["overall_risk"] == "low"
        assert merged["risk_counts"]["high"] == 0
        assert "未发现" in merged["summary"]

    def test_multiple_scenes_with_risks(self) -> None:
        scene_results = [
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
            },
            {
                "scene_number": 2,
                "risks": [
                    {
                        "type": "迷信",
                        "level": "medium",
                        "content": "迷信台词",
                        "regulation": "标准",
                        "suggestion": "修改",
                    }
                ],
            },
        ]
        merged = merge_scene_results(scene_results, 3)
        assert merged["overall_risk"] == "high"
        assert merged["risk_counts"]["high"] == 1
        assert merged["risk_counts"]["medium"] == 1
        assert len(merged["scenes"]) == 2

    def test_partial_results_flag(self) -> None:
        scene_results = [
            {"scene_number": 1, "risks": []},
            _scene_error_result(2, "超时"),
        ]
        merged = merge_scene_results(scene_results, 3)
        assert merged.get("partial") is True

    def test_no_partial_flag_when_all_succeed(self) -> None:
        scene_results = [
            {"scene_number": 1, "risks": []},
            {"scene_number": 2, "risks": []},
        ]
        merged = merge_scene_results(scene_results, 2)
        assert "partial" not in merged


class TestAnalyzeScene:
    """Test single-scene analysis with mocked API."""

    def _mock_response(self, content: str) -> MagicMock:
        choice = MagicMock()
        choice.message.content = content
        response = MagicMock()
        response.choices = [choice]
        return response

    @patch("ai_shorttv.analyzer.OpenAI")
    def test_successful_scene(self, mock_openai_cls: MagicMock) -> None:
        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client

        api_result = {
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
        mock_client.chat.completions.create.return_value = (
            self._mock_response(json.dumps(api_result))
        )

        result = analyze_scene(1, "场景内容")
        assert result["scene_number"] == 1
        assert len(result["risks"]) == 1

    @patch("ai_shorttv.analyzer.OpenAI")
    def test_scene_error_preserves_number(
        self, mock_openai_cls: MagicMock
    ) -> None:
        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client
        mock_client.chat.completions.create.side_effect = Exception(
            "timeout"
        )

        result = analyze_scene(5, "场景内容")
        assert result["scene_number"] == 5
        assert result.get("error") is True


class TestAnalyzeCompliance:
    """Test the main generator-based analysis with mocked API."""

    def _make_script(self, scene_count: int) -> Script:
        scenes = [
            Scene(
                scene_num=i + 1,
                content=f"第{i + 1}场 他拿出了武器准备犯罪",
            )
            for i in range(scene_count)
        ]
        return Script(
            filename="test.txt",
            raw_text="\n\n".join(s.content for s in scenes),
            scenes=scenes,
        )

    def _mock_response(self, content: str) -> MagicMock:
        choice = MagicMock()
        choice.message.content = content
        response = MagicMock()
        response.choices = [choice]
        return response

    @patch("ai_shorttv.analyzer.load_scene_cache", return_value=None)
    @patch("ai_shorttv.analyzer.save_scene_cache")
    @patch("ai_shorttv.analyzer.OpenAI")
    def test_yields_per_scene(
        self,
        mock_openai_cls: MagicMock,
        mock_save_cache: MagicMock,
        mock_load_cache: MagicMock,
    ) -> None:
        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client

        scene_result = {"scene_number": 1, "risks": []}
        mock_client.chat.completions.create.return_value = (
            self._mock_response(json.dumps(scene_result))
        )

        script = self._make_script(2)
        results = list(analyze_compliance(script))
        assert len(results) == 2

    @patch("ai_shorttv.analyzer.load_scene_cache", return_value=None)
    @patch("ai_shorttv.analyzer.save_scene_cache")
    @patch("ai_shorttv.analyzer.OpenAI")
    def test_error_recovery(
        self,
        mock_openai_cls: MagicMock,
        mock_save_cache: MagicMock,
        mock_load_cache: MagicMock,
    ) -> None:
        mock_client = MagicMock()
        mock_openai_cls.return_value = mock_client

        scene_result = {"scene_number": 1, "risks": []}
        mock_client.chat.completions.create.side_effect = [
            self._mock_response(json.dumps(scene_result)),
            Exception("timeout"),
        ]

        script = self._make_script(2)
        results = list(analyze_compliance(script))
        assert len(results) == 2
        final = results[-1]
        assert final.get("partial") is True
        assert len(final["scenes"]) == 2

    @patch("ai_shorttv.analyzer.OpenAI")
    def test_empty_script(self, mock_openai_cls: MagicMock) -> None:
        script = Script(filename="empty.txt", raw_text="", scenes=[])
        results = list(analyze_compliance(script))
        assert len(results) == 1
        assert results[0].get("error") is True
