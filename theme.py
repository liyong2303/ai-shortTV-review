from typing import Iterable

import gradio as gr
from gradio.themes.base import Base
from gradio.themes.utils import colors, fonts, sizes


class ComplianceTheme(Base):
    def __init__(self):
        super().__init__(
            primary_hue=colors.indigo,
            secondary_hue=colors.stone,
            neutral_hue=colors.stone,
            spacing_size=sizes.spacing_md,
            radius_size=sizes.radius_sm,
            text_size=sizes.text_md,
            font=(
                fonts.GoogleFont("Noto+Sans+SC"),
                "system-ui",
                "sans-serif",
            ),
            font_mono=(
                fonts.GoogleFont("IBM+Plex+Mono"),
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


RISK_COLORS = {
    "high": "#DC2626",
    "medium": "#D97706",
    "low": "#059669",
}

RISK_BG_COLORS = {
    "high": "#FEF2F2",
    "medium": "#FFFBEB",
    "low": "#ECFDF5",
}

RISK_LABELS = {
    "high": "🔴 明确违规",
    "medium": "🟡 潜在风险",
    "low": "🟢 无问题",
}

RISK_COLOR_MAP = {
    "high": RISK_COLORS["high"],
    "medium": RISK_COLORS["medium"],
    "low": RISK_COLORS["low"],
}
