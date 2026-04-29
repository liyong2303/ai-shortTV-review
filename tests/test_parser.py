"""Tests for parser module."""

from __future__ import annotations

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from ai_shorttv.parser import Scene, Script, ScriptPart, _read_txt, _split_scenes, parse_script


class TestParseTxt:
    """Test .txt file parsing."""

    def _write_txt(self, content: str) -> str:
        tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        tmp.write(content)
        tmp.close()
        return tmp.name

    def test_basic_scene_split(self) -> None:
        path = self._write_txt(
            "第一场：开场\n\n对白内容\n\n第二场：高潮\n\n更多对白"
        )
        script = parse_script(path)
        assert len(script.scenes) == 2
        assert script.scenes[0].scene_num == 1
        assert script.scenes[1].scene_num == 2

    def test_no_scene_header_falls_into_single_scene(self) -> None:
        path = self._write_txt("纯对白内容\n\n没有场景标题")
        script = parse_script(path)
        assert len(script.scenes) == 1
        assert script.scenes[0].scene_num == 1

    def test_empty_file_raises(self) -> None:
        path = self._write_txt("   \n\n  \n")
        with pytest.raises(ValueError, match="内容为空"):
            parse_script(path)

    def test_nonexistent_file_raises(self) -> None:
        with pytest.raises(ValueError, match="文件不存在"):
            parse_script("/nonexistent/file.txt")

    def test_unsupported_format_raises(self) -> None:
        tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False
        )
        tmp.write("a,b")
        tmp.close()
        with pytest.raises(ValueError, match="不支持的文件格式"):
            parse_script(tmp.name)

    def test_script_char_count(self) -> None:
        path = self._write_txt("短文本")
        script = parse_script(path)
        assert script.char_count == 3


class TestScriptDataclass:
    """Test Script frozen dataclass."""

    def test_frozen(self) -> None:
        script = Script(filename="a.txt", raw_text="hello", scenes=[])
        with pytest.raises(AttributeError):
            script.filename = "b.txt"  # type: ignore[misc]

    def test_char_count_property(self) -> None:
        script = Script(
            filename="a.txt", raw_text="hello world", scenes=[]
        )
        assert script.char_count == 11


class TestSceneDataclass:
    """Test Scene frozen dataclass."""

    def test_default_parts(self) -> None:
        scene = Scene(scene_num=1, content="test")
        assert scene.parts == []

    def test_frozen(self) -> None:
        scene = Scene(scene_num=1, content="test", parts=[])
        with pytest.raises(AttributeError):
            scene.scene_num = 2  # type: ignore[misc]


class TestReadTxt:
    """Test _read_txt encoding handling."""

    def test_utf8_file(self, tmp_path: Path) -> None:
        f = tmp_path / "test.txt"
        f.write_text("中文内容", encoding="utf-8")
        assert _read_txt(f) == "中文内容"

    def test_gbk_fallback(self, tmp_path: Path) -> None:
        f = tmp_path / "test.txt"
        f.write_bytes("中文内容".encode("gbk"))
        assert _read_txt(f) == "中文内容"


class TestSplitScenes:
    """Test _split_scenes scene boundary detection."""

    def test_scene_header_with_第(self) -> None:
        text = "第一场：开场\n\n对白\n\n第二场：高潮\n\n更多"
        scenes = _split_scenes(text)
        assert len(scenes) == 2

    def test_scene_header_case_insensitive(self) -> None:
        text = "Scene 1\n\nDialogue\n\nScene 2\n\nMore"
        scenes = _split_scenes(text)
        assert len(scenes) == 2

    def test_场_must_be_in_first_10_chars(self) -> None:
        text = "这是一个很长的标题里有场字\n\n内容"
        scenes = _split_scenes(text)
        assert len(scenes) == 1  # not a scene header


class TestReadDocx:
    """Test .docx file parsing."""

    def test_basic_docx(self, tmp_path: Path) -> None:
        from docx import Document

        doc = Document()
        h = doc.add_heading("第一场：开场", level=2)
        p = doc.add_paragraph("这是对白")
        f = tmp_path / "test.docx"
        doc.save(str(f))

        from ai_shorttv.parser import _read_docx

        raw_text, scenes = _read_docx(f)
        assert "第一场" in raw_text
        assert "对白" in raw_text
