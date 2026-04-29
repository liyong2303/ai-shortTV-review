from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from loguru import logger

from ai_shorttv.config import MAX_SCENE_CHARS, MAX_SCRIPT_CHARS


@dataclass(frozen=True)
class ScriptPart:
    """A typed segment of script content."""

    type: str  # "dialogue", "stage_direction", "character_name", "narration", "scene_header"
    text: str


@dataclass(frozen=True)
class Scene:
    """A single scene from the script."""

    scene_num: int
    content: str
    parts: list[ScriptPart] = field(default_factory=list)


@dataclass(frozen=True)
class Script:
    """Parsed script with metadata and scene breakdown."""

    filename: str
    raw_text: str
    scenes: list[Scene]

    @property
    def char_count(self) -> int:
        """Return total character count of raw script text."""
        return len(self.raw_text)


def parse_script(file_path: str) -> Script:
    """Parse a .txt or .docx script file into structured Script object.

    Args:
        file_path: Path to the script file.

    Returns:
        Parsed Script with scenes and parts.

    Raises:
        ValueError: If file doesn't exist, format unsupported, too long, or empty.
    """
    path = Path(file_path)
    if not path.exists():
        raise ValueError(f"文件不存在: {file_path}")

    ext = path.suffix.lower()
    if ext == ".txt":
        raw_text = _read_txt(path)
        scenes = _split_scenes(raw_text)
    elif ext == ".docx":
        raw_text, scenes = _read_docx(path)
    else:
        raise ValueError(
            f"不支持的文件格式: {ext}，请上传 .txt 或 .docx 文件"
        )

    if len(raw_text) > MAX_SCRIPT_CHARS:
        logger.warning(
            "剧本较长: {} 字符（建议 {} 字符以内），将分段分析",
            len(raw_text),
            MAX_SCRIPT_CHARS,
        )

    if not raw_text.strip():
        raise ValueError("剧本内容为空，请检查文件")

    expanded = _expand_long_scenes(scenes, MAX_SCENE_CHARS)

    return Script(filename=path.name, raw_text=raw_text, scenes=expanded)


def _read_txt(path: Path) -> str:
    """Read a .txt file with UTF-8 fallback to GBK."""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="gbk")


def _split_scenes(text: str) -> list[Scene]:
    """Split plain text into scenes by detecting scene headers.

    A scene header is a paragraph starting with '第' and containing '场'
    within the first 10 chars, or starting with 'scene' (case-insensitive).
    """
    scenes: list[Scene] = []
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    current_scene_num = 0
    current_parts: list[str] = []

    for para in paragraphs:
        is_scene_header = (
            para.startswith("第") and "场" in para[:10]
        ) or para.lower().startswith("scene")

        if is_scene_header:
            if current_parts:
                current_scene_num += 1
                content = "\n\n".join(current_parts)
                scenes.append(
                    Scene(
                        scene_num=current_scene_num,
                        content=content,
                        parts=[ScriptPart(type="narration", text=content)],
                    )
                )
                current_parts = []
            current_parts.append(para)
        else:
            current_parts.append(para)

    if current_parts:
        current_scene_num += 1
        content = "\n\n".join(current_parts)
        scenes.append(
            Scene(
                scene_num=current_scene_num,
                content=content,
                parts=[ScriptPart(type="narration", text=content)],
            )
        )

    if not scenes:
        scenes.append(
            Scene(
                scene_num=1,
                content=text,
                parts=[ScriptPart(type="narration", text=text)],
            )
        )

    return scenes


def _read_docx(path: Path) -> tuple[str, list[Scene]]:
    """Parse a .docx file preserving scene structure and paragraph types.

    Args:
        path: Path to the .docx file.

    Returns:
        Tuple of (raw text, list of Scene objects).
    """
    from docx import Document

    doc = Document(str(path))

    paragraphs: list[dict[str, str]] = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue

        style_name = para.style.name.lower() if para.style else ""
        is_bold = any(
            run.bold for run in para.runs if run.bold is not None
        )

        if "heading" in style_name:
            p_type = "scene_header"
        elif is_bold and text.startswith(("(", "（")):
            p_type = "stage_direction"
        elif is_bold and len(text) <= 20:
            p_type = "character_name"
        else:
            p_type = "dialogue"

        paragraphs.append({"type": p_type, "text": text})

    raw_text = "\n\n".join(p["text"] for p in paragraphs)

    scenes: list[Scene] = []
    current_scene_num = 0
    current_parts: list[ScriptPart] = []

    for p in paragraphs:
        if p["type"] == "scene_header":
            if current_parts:
                current_scene_num += 1
                content = "\n\n".join(pt.text for pt in current_parts)
                scenes.append(
                    Scene(
                        scene_num=current_scene_num,
                        content=content,
                        parts=list(current_parts),
                    )
                )
                current_parts = []
            current_parts.append(
                ScriptPart(type="scene_header", text=p["text"])
            )
        else:
            current_parts.append(
                ScriptPart(type=p["type"], text=p["text"])
            )

    if current_parts:
        current_scene_num += 1
        content = "\n\n".join(pt.text for pt in current_parts)
        scenes.append(
            Scene(
                scene_num=current_scene_num,
                content=content,
                parts=list(current_parts),
            )
        )

    if not scenes:
        scenes.append(
            Scene(
                scene_num=1,
                content=raw_text,
                parts=[ScriptPart(type="narration", text=raw_text)],
            )
        )

    return raw_text, scenes


def _expand_long_scenes(
    scenes: list[Scene], max_chars: int
) -> list[Scene]:
    """Split scenes whose content exceeds max_chars by paragraphs.

    Args:
        scenes: Original scene list.
        max_chars: Maximum characters per scene.

    Returns:
        Scene list with long scenes split into numbered sub-scenes.
    """
    result: list[Scene] = []
    for scene in scenes:
        if len(scene.content) <= max_chars:
            result.append(scene)
            continue

        logger.info(
            "场景 {} 超长（{} 字符），按段落拆分",
            scene.scene_num,
            len(scene.content),
        )

        paragraphs = [p.strip() for p in scene.content.split("\n\n") if p.strip()]
        chunks: list[str] = []
        current_chunk: list[str] = []
        current_len = 0

        for para in paragraphs:
            if current_len + len(para) + 2 > max_chars and current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = []
                current_len = 0
            current_chunk.append(para)
            current_len += len(para) + 2

        if current_chunk:
            chunks.append("\n\n".join(current_chunk))

        for i, chunk in enumerate(chunks):
            sub_num = scene.scene_num * 100 + i + 1
            result.append(
                Scene(
                    scene_num=sub_num,
                    content=chunk,
                    parts=[ScriptPart(type="narration", text=chunk)],
                )
            )

    return result
