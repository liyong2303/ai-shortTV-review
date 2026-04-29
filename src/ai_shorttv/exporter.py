from __future__ import annotations

import tempfile
from datetime import datetime
from pathlib import Path

from loguru import logger

from ai_shorttv.theme import RISK_LABELS

RISK_ORDER = {"high": 0, "medium": 1, "low": 2}


def export_pdf(result: dict, filename: str) -> str:
    """Generate a PDF compliance review report.

    Args:
        result: Analysis result dict from analyzer.
        filename: Original script filename.

    Returns:
        Path to the generated PDF file.
    """
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    output_path = _temp_path(filename, ".pdf")

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=18,
        spaceAfter=6 * mm,
    )
    heading_style = ParagraphStyle(
        "ReportHeading",
        parent=styles["Heading2"],
        fontSize=13,
        spaceAfter=3 * mm,
        spaceBefore=6 * mm,
    )
    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
    )
    risk_high_style = ParagraphStyle(
        "RiskHigh",
        parent=body_style,
        textColor=colors.red,
    )

    elements: list = []

    elements.append(Paragraph("短剧合规审查报告", title_style))
    elements.append(Paragraph(f"文件：{filename}", body_style))
    elements.append(
        Paragraph(
            f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            body_style,
        )
    )
    elements.append(Spacer(1, 4 * mm))

    overall = result.get("overall_risk", "unknown")
    counts = result.get("risk_counts", {})
    summary = result.get("summary", "")

    risk_label = {"high": "高风险", "medium": "中风险", "low": "低风险"}

    elements.append(
        Paragraph(
            f"总体风险等级：{risk_label.get(overall, '未知')}",
            body_style,
        )
    )
    elements.append(Paragraph(f"摘要：{summary}", body_style))
    elements.append(Spacer(1, 4 * mm))

    stat_data = [
        ["等级", "数量"],
        ["明确违规", str(counts.get("high", 0))],
        ["潜在风险", str(counts.get("medium", 0))],
        ["无问题", str(counts.get("low", 0))],
    ]
    stat_table = Table(stat_data, colWidths=[60 * mm, 30 * mm])
    stat_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.Color(0.9, 0.9, 0.9)),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("ALIGN", (1, 0), (1, -1), "CENTER"),
            ]
        )
    )
    elements.append(stat_table)
    elements.append(Spacer(1, 6 * mm))

    for scene in result.get("scenes", []):
        risks = scene.get("risks", [])
        if not risks:
            continue

        scene_num = scene.get("scene_number", "?")
        elements.append(Paragraph(f"第{scene_num}场", heading_style))

        for risk in sorted(
            risks, key=lambda r: RISK_ORDER.get(r.get("level", "low"), 2)
        ):
            level = risk.get("level", "medium")
            level_text = RISK_LABELS.get(level, level)
            style = risk_high_style if level == "high" else body_style

            elements.append(
                Paragraph(
                    f"{level_text} [{risk.get('type', '未知')}]",
                    style,
                )
            )
            elements.append(
                Paragraph(
                    f"原文：{risk.get('content', '')}",
                    body_style,
                )
            )
            elements.append(
                Paragraph(
                    f"违反标准：{risk.get('regulation', '未说明')}",
                    body_style,
                )
            )
            elements.append(
                Paragraph(
                    f"修改建议：{risk.get('suggestion', '未提供')}",
                    body_style,
                )
            )
            elements.append(Spacer(1, 2 * mm))

    elements.append(Spacer(1, 10 * mm))
    elements.append(Paragraph("签字栏", heading_style))
    elements.append(
        Table(
            [["审核人：", "", "日期：", ""]],
            colWidths=[20 * mm, 40 * mm, 20 * mm, 40 * mm],
        )
    )

    doc.build(elements)
    logger.info("PDF报告已生成: {}", output_path)
    return output_path


def export_word(result: dict, filename: str) -> str:
    """Generate a Word compliance review report.

    Args:
        result: Analysis result dict from analyzer.
        filename: Original script filename.

    Returns:
        Path to the generated .docx file.
    """
    from docx import Document
    from docx.shared import Pt, RGBColor

    output_path = _temp_path(filename, ".docx")

    doc = Document()

    doc.add_heading("短剧合规审查报告", level=0)

    doc.add_paragraph(f"文件：{filename}")
    doc.add_paragraph(
        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )

    overall = result.get("overall_risk", "unknown")
    counts = result.get("risk_counts", {})
    summary = result.get("summary", "")

    risk_label = {"high": "高风险", "medium": "中风险", "low": "低风险"}

    doc.add_paragraph(f"总体风险等级：{risk_label.get(overall, '未知')}")
    doc.add_paragraph(f"摘要：{summary}")

    table = doc.add_table(rows=4, cols=2, style="Table Grid")
    table.rows[0].cells[0].text = "等级"
    table.rows[0].cells[1].text = "数量"
    table.rows[1].cells[0].text = "明确违规"
    table.rows[1].cells[1].text = str(counts.get("high", 0))
    table.rows[2].cells[0].text = "潜在风险"
    table.rows[2].cells[1].text = str(counts.get("medium", 0))
    table.rows[3].cells[0].text = "无问题"
    table.rows[3].cells[1].text = str(counts.get("low", 0))

    for scene in result.get("scenes", []):
        risks = scene.get("risks", [])
        if not risks:
            continue

        scene_num = scene.get("scene_number", "?")
        doc.add_heading(f"第{scene_num}场", level=2)

        for risk in sorted(
            risks, key=lambda r: RISK_ORDER.get(r.get("level", "low"), 2)
        ):
            level = risk.get("level", "medium")
            level_text = RISK_LABELS.get(level, level)

            p = doc.add_paragraph()
            run = p.add_run(f"{level_text} [{risk.get('type', '未知')}]")
            run.bold = True
            if level == "high":
                run.font.color.rgb = RGBColor(0xDC, 0x26, 0x26)

            doc.add_paragraph(
                f"原文：{risk.get('content', '')}"
            )
            doc.add_paragraph(
                f"违反标准：{risk.get('regulation', '未说明')}"
            )
            doc.add_paragraph(
                f"修改建议：{risk.get('suggestion', '未提供')}"
            )

    doc.add_heading("签字栏", level=2)
    sign_table = doc.add_table(rows=1, cols=4, style="Table Grid")
    sign_table.rows[0].cells[0].text = "审核人："
    sign_table.rows[0].cells[2].text = "日期："

    doc.save(output_path)
    logger.info("Word报告已生成: {}", output_path)
    return output_path


def _temp_path(original_filename: str, suffix: str) -> str:
    """Create a temp file path based on original filename.

    Args:
        original_filename: Original script filename.
        suffix: File extension (.pdf or .docx).

    Returns:
        Absolute path string for the output file.
    """
    stem = Path(original_filename).stem
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    tmp = tempfile.NamedTemporaryFile(
        prefix=f"{stem}_审查报告_{timestamp}",
        suffix=suffix,
        delete=False,
    )
    tmp.close()
    return tmp.name
