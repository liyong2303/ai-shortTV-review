from __future__ import annotations

import json
import tempfile
from pathlib import Path

import gradio as gr
from loguru import logger

from ai_shorttv.analyzer import analyze_compliance, merge_scene_results
from ai_shorttv.config import check_api_key
from ai_shorttv.exporter import export_pdf, export_word
from ai_shorttv.history import history_choices, list_history, load_analysis, save_analysis
from ai_shorttv.parser import parse_script
from ai_shorttv.rules import load_rules, rules_from_json, rules_to_json, save_rules
from ai_shorttv.sample import SAMPLE_SCRIPT, SAMPLE_SCRIPT_NAME
from ai_shorttv.theme import RISK_COLOR_MAP, RISK_LABELS, ComplianceTheme


def _format_inline(
    result: dict, script_text: str
) -> list[tuple[str, str | None]]:
    """Format analysis result as HighlightedText annotations."""
    if result.get("error"):
        return [(result.get("error_message", "分析失败"), None)]

    annotations: list[tuple[str, str | None]] = []
    risk_contents: dict[str, str] = {}

    for scene in result.get("scenes", []):
        for risk in scene.get("risks", []):
            content = risk.get("content", "")
            if content:
                risk_contents[content.strip()] = risk.get("level", "medium")

    if not risk_contents:
        annotations.append((script_text, None))
        return annotations

    remaining = script_text
    for risk_content, level in sorted(
        risk_contents.items(), key=lambda x: -len(x[0])
    ):
        idx = remaining.find(risk_content)
        if idx == -1:
            continue
        if idx > 0:
            annotations.append((remaining[:idx], None))
        annotations.append((risk_content, level))
        remaining = remaining[idx + len(risk_content) :]

    if remaining:
        annotations.append((remaining, None))

    if not annotations:
        annotations.append((script_text, None))

    return annotations


def _format_summary(result: dict, filename: str) -> str:
    """Format analysis result as Markdown risk summary report."""
    if result.get("error"):
        return f"## ❌ 分析失败\n\n{result.get('error_message', '未知错误')}"

    overall = result.get("overall_risk", "unknown")
    counts = result.get("risk_counts", {})
    summary = result.get("summary", "")

    risk_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢", "unknown": "⚪"}
    risk_label = {"high": "高风险", "medium": "中风险", "low": "低风险"}

    md = f"""## 合规审查报告

**文件：** {filename}
**总体风险等级：** {risk_emoji.get(overall, '⚪')} {risk_label.get(overall, '未知')}
**摘要：** {summary}

### 风险统计

| 等级 | 数量 |
|------|------|
| 🔴 明确违规 | {counts.get('high', 0)} |
| 🟡 潜在风险 | {counts.get('medium', 0)} |
| 🟢 无问题 | {counts.get('low', 0)} |

---

"""

    for scene in result.get("scenes", []):
        risks = scene.get("risks", [])
        if not risks:
            continue

        md += f"### 第{scene.get('scene_number', '?')}场\n\n"
        for risk in risks:
            level = risk.get("level", "medium")
            md += f"**{RISK_LABELS.get(level, '')} [{risk.get('type', '未知')}]**\n\n"
            md += f"> {risk.get('content', '')}\n\n"
            md += f"- **违反标准：** {risk.get('regulation', '未说明')}\n"
            md += f"- **修改建议：** {risk.get('suggestion', '未提供')}\n\n"

    return md


def _do_analyze(
    file_path: str | None,
    enabled_rule_names: list[str],
    progress: gr.Progress = None,  # type: ignore[assignment]
):
    """Run compliance analysis on uploaded script file, yielding progressive results.

    Args:
        file_path: Path to uploaded script file.
        enabled_rule_names: Names of rules to apply.
        progress: Gradio progress bar callback.

    Yields:
        Tuple of (inline annotations, summary markdown, history dropdown update).
    """
    if not file_path:
        yield _empty_inline(), "## 请先上传剧本文件", _update_history_dropdown()
        return

    progress(0.05, desc="正在读取文件...")

    try:
        script = parse_script(file_path)
    except ValueError as e:
        yield (
            _empty_inline(),
            f"## ❌ 文件读取失败\n\n{e}",
            _update_history_dropdown(),
        )
        return

    all_rules = load_rules()
    enabled_rules = [r for r in all_rules if r["name"] in enabled_rule_names]
    if not enabled_rules:
        enabled_rules = all_rules

    for result in analyze_compliance(
        script=script,
        enabled_rules=enabled_rules,
        progress=progress,
    ):
        inline = _format_inline(result, script.raw_text)
        summary = _format_summary(result, script.filename)
        yield inline, summary, gr.update()

    progress(0.95, desc="正在保存记录...")

    save_analysis(
        filename=script.filename,
        result=result,
        rules=enabled_rules,
    )

    global _last_result, _last_filename  # noqa: PLW0603
    _last_result = result
    _last_filename = script.filename

    progress(1.0, desc="分析完成！")

    inline = _format_inline(result, script.raw_text)
    summary = _format_summary(result, script.filename)
    yield inline, summary, _update_history_dropdown()


def _load_sample() -> str:
    """Write sample script to a temp file and return its path."""
    tmp = tempfile.NamedTemporaryFile(
        mode="w", suffix=".txt", delete=False, encoding="utf-8"
    )
    tmp.write(SAMPLE_SCRIPT)
    tmp.close()
    return tmp.name


def _save_rules_json(json_str: str) -> str:
    """Parse and persist rules from JSON editor string.

    Returns:
        Status message with success or error details.
    """
    rules, errors = rules_from_json(json_str)
    if errors:
        return "❌ 规则保存失败：\n" + "\n".join(f"- {e}" for e in errors)
    save_errors = save_rules(rules)
    if save_errors:
        return "❌ 规则保存失败：\n" + "\n".join(f"- {e}" for e in save_errors)
    return "✅ 规则已保存"


def _load_history_record(
    history_id: str,
) -> tuple[list[tuple[str, str | None]], str]:
    """Load a history record and format its results.

    Args:
        history_id: ID of the history record to load.

    Returns:
        Tuple of (inline annotations, summary markdown).
    """
    if not history_id:
        return _empty_inline(), "## 请选择一条历史记录"
    record = load_analysis(history_id)
    if not record:
        return _empty_inline(), "## ❌ 记录加载失败"

    result = record.get("result", {})
    filename = record.get("filename", "未知")
    inline = _format_inline(result, "")
    summary = _format_summary(result, filename)
    return inline, summary


def _empty_inline() -> list[tuple[str, str | None]]:
    """Return empty HighlightedText value."""
    return [("", None)]


def _update_history_dropdown() -> dict:
    """Return gr.update dict to refresh history dropdown choices."""
    choices = history_choices()
    if not choices:
        return gr.update(choices=[], value=None)
    return gr.update(choices=[c[0] for c in choices], value=None)


_last_result: dict = {}
_last_filename: str = ""


def _export_pdf_click() -> str | None:
    """Export current analysis result as PDF."""
    if not _last_result or _last_result.get("error"):
        return None
    return export_pdf(_last_result, _last_filename)


def _export_word_click() -> str | None:
    """Export current analysis result as Word."""
    if not _last_result or _last_result.get("error"):
        return None
    return export_word(_last_result, _last_filename)


WELCOME_MD = """## 📋 短剧合规预审工具

上传剧本文件，30秒内得到合规审查报告。

**支持格式：** .txt、.docx
**审核规则：** 8类广电审核标准
**输出方式：** 行内标注 + 风险摘要

---

点击左下角 **「试试示例剧本」** 快速体验，或直接上传你的剧本文件。
"""


def build_app() -> gr.Blocks:
    """Construct and return the Gradio application."""
    rules = load_rules()
    rule_names = [r["name"] for r in rules]
    rules_json = rules_to_json(rules)

    with gr.Blocks(title="短剧合规预审") as app:
        gr.Markdown("# 短剧合规预审")

        with gr.Row():
            # ---- Left: Control Panel ----
            with gr.Column(scale=1, elem_classes="control-panel"):
                file_input = gr.File(
                    label="上传剧本",
                    file_types=[".txt", ".docx"],
                    type="filepath",
                )

                analyze_btn = gr.Button(
                    "开始分析", variant="primary", size="lg"
                )

                sample_btn = gr.Button(
                    "试试示例剧本", variant="secondary", size="sm"
                )

                rule_checkbox = gr.CheckboxGroup(
                    choices=rule_names,
                    value=rule_names,
                    label="审核规则",
                )

                with gr.Accordion("审核规则编辑器", open=False):
                    rules_editor = gr.Code(
                        value=rules_json,
                        language="json",
                        label="规则JSON",
                        lines=15,
                    )
                    save_rules_btn = gr.Button("保存规则", size="sm")
                    rules_status = gr.Markdown("")

                with gr.Accordion("历史记录", open=False):
                    history_dropdown = gr.Dropdown(
                        choices=[c[0] for c in history_choices()],
                        label="选择历史记录",
                        filterable=True,
                    )
                    load_history_btn = gr.Button("加载记录", size="sm")

            # ---- Right: Results Panel ----
            with gr.Column(scale=2):
                with gr.Tabs():
                    with gr.Tab("行内标注"):
                        inline_output = gr.HighlightedText(
                            value=_empty_inline(),
                            color_map=RISK_COLOR_MAP,
                            show_legend=True,
                            combine_adjacent=True,
                            label="",
                        )
                    with gr.Tab("风险摘要"):
                        summary_output = gr.Markdown(WELCOME_MD)

                with gr.Row():
                    export_pdf_btn = gr.Button(
                        "导出 PDF", variant="secondary", size="sm"
                    )
                    export_word_btn = gr.Button(
                        "导出 Word", variant="secondary", size="sm"
                    )
                    export_file = gr.File(
                        label="下载报告", visible=True
                    )

        # ---- Events ----
        analyze_btn.click(
            fn=_do_analyze,
            inputs=[file_input, rule_checkbox],
            outputs=[inline_output, summary_output, history_dropdown],
        )

        sample_btn.click(
            fn=lambda: _load_sample(),
            outputs=[file_input],
        )

        save_rules_btn.click(
            fn=_save_rules_json,
            inputs=[rules_editor],
            outputs=[rules_status],
        )

        def _on_history_select(label_text: str) -> tuple[
            list[tuple[str, str | None]], str
        ]:
            choices = history_choices()
            for label, hid in choices:
                if label == label_text:
                    return _load_history_record(hid)
            return _empty_inline(), "## ❌ 记录未找到"

        load_history_btn.click(
            fn=_on_history_select,
            inputs=[history_dropdown],
            outputs=[inline_output, summary_output],
        )

        export_pdf_btn.click(
            fn=_export_pdf_click,
            outputs=[export_file],
        )

        export_word_btn.click(
            fn=_export_word_click,
            outputs=[export_file],
        )

    return app


def main() -> None:
    """Entry point: check config and launch Gradio app."""
    error = check_api_key()
    if error:
        logger.warning(error)

    app = build_app()
    app.queue()
    app.launch(
        share=False,
        show_error=True,
        ssr_mode=False,
        theme=ComplianceTheme(),
        css="""
        .control-panel { max-width: 360px; }
        .empty-hint { color: #78716C; text-align: center; padding: 40px 20px; }
        """,
    )


if __name__ == "__main__":
    main()
