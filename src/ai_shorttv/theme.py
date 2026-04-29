from __future__ import annotations

from typing import Iterable

import gradio as gr
from gradio.themes.base import Base
from gradio.themes.utils import colors, fonts, sizes


class ComplianceTheme(Base):
    """Custom Gradio theme for compliance review tool.

    Indigo primary + stone neutrals + small radius.
    Noto Sans SC for CJK, IBM Plex Mono for code.
    """

    def __init__(self) -> None:
        super().__init__(
            primary_hue=colors.indigo,
            secondary_hue=colors.stone,
            neutral_hue=colors.stone,
            spacing_size=sizes.spacing_md,
            radius_size=sizes.radius_sm,
            text_size=sizes.text_md,
            font=(
                fonts.GoogleFont("Noto_Sans+SC"),
                "system-ui",
                "sans-serif",
            ),
            font_mono=(
                fonts.GoogleFont("IBM_Plex_Mono"),
                "ui-monospace",
                "monospace",
            ),
        )
        super().set(
            body_background_fill="*neutral_50",
            button_primary_background_fill="*primary_600",
            button_primary_background_fill_hover="*primary_700",
            button_primary_text_color="white",
            block_border_width="1px",
            block_border_color="*neutral_200",
            block_shadow="none",
            input_border_color="*neutral_300",
            input_background_fill="white",
            block_title_text_weight="600",
            block_title_text_size="*text_md",
        )


RISK_COLORS: dict[str, str] = {
    "high": "#DC2626",
    "medium": "#D97706",
    "low": "#059669",
}

RISK_BG_COLORS: dict[str, str] = {
    "high": "#FEF2F2",
    "medium": "#FFFBEB",
    "low": "#ECFDF5",
}

RISK_LABELS: dict[str, str] = {
    "high": "🔴 明确违规",
    "medium": "🟡 潜在风险",
    "low": "🟢 无问题",
}

RISK_COLOR_MAP: dict[str, str] = {
    "high": RISK_COLORS["high"],
    "medium": RISK_COLORS["medium"],
    "low": RISK_COLORS["low"],
}
