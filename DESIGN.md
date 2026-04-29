# Design System: AI短剧合规预审工具

## Design Philosophy

This is a **professional compliance tool**, not a marketing demo. The design should feel like working with a competent, experienced auditor. Calm, authoritative, efficient. No decorative elements. Every pixel earns its place.

**Classifier:** APP UI (workspace-driven, task-focused)

**One-line principle:** The tool should feel like a well-organized desk, not a dashboard.

## Color System

### Risk Colors (semantic, accessible)

| Level | Color | Hex | CSS Variable | Usage |
|-------|-------|-----|-------------|-------|
| High (违规) | Crimson | `#DC2626` | `--risk-high` | Definite violation, must fix |
| Medium (风险) | Amber | `#D97706` | `--risk-medium` | Potential risk, should fix |
| Low (通过) | Emerald | `#059669` | `--risk-low` | No issue detected |
| High bg | Crimson 10% | `#FEF2F2` | `--risk-high-bg` | Highlight background |
| Medium bg | Amber 10% | `#FFFBEB` | `--risk-medium-bg` | Highlight background |
| Low bg | Emerald 10% | `#ECFDF5` | `--risk-low-bg` | Highlight background |

**Accessibility:** Risk colors always appear with a text label or icon. Never color-only encoding.

### Neutral Palette (warm-cool mix, leaning warm)

| Usage | Hex | CSS Variable |
|-------|-----|-------------|
| Background | `#FAFAF9` | `--bg-primary` |
| Surface | `#FFFFFF` | `--bg-surface` |
| Surface elevated | `#FFFFFF` | `--bg-elevated` |
| Border | `#E7E5E4` | `--border-default` |
| Border focus | `#A8A29E` | `--border-focus` |
| Text primary | `#1C1917` | `--text-primary` |
| Text secondary | `#78716C` | `--text-secondary` |
| Text muted | `#A8A29E` | `--text-muted` |

### Accent Color

| Usage | Hex | CSS Variable |
|-------|-----|-------------|
| Primary accent | `#4F46E5` (Indigo) | `--accent-primary` |
| Primary hover | `#4338CA` | `--accent-primary-hover` |
| Primary text on accent | `#FFFFFF` | `--accent-text` |

Why indigo instead of the usual Gradio blue? It reads as "professional tool" rather than "generic SaaS demo".

## Typography

### Font Stack

```css
--font-sans: 'Noto Sans SC', 'Noto Sans', system-ui, -apple-system, sans-serif;
--font-mono: 'IBM Plex Mono', 'JetBrains Mono', ui-monospace, monospace;
```

**Rationale:** Noto Sans SC is the best free CJK web font. IBM Plex Mono for script/rule editing areas where character distinction matters.

### Type Scale

| Role | Size | Weight | Line-height | Usage |
|------|------|--------|-------------|-------|
| H1 | 24px | 700 | 1.25 | Page title |
| H2 | 20px | 600 | 1.3 | Section headers |
| H3 | 16px | 600 | 1.4 | Card/panel headers |
| Body | 15px | 400 | 1.6 | All body text |
| Caption | 13px | 400 | 1.5 | Labels, timestamps |
| Code | 14px | 400 | 1.5 | Script content, rules |

Body at 15px (not 14px, not 16px). 14px is slightly small for CJK. 16px feels too loose for a dense workspace. 15px is the sweet spot.

## Layout

### Desktop (>= 1024px): Two-column

```
┌──────────────────────────────────────────────────────┐
│  短剧合规预审                                         │
├──────────────┬───────────────────────────────────────┤
│              │                                       │
│  上传剧本     │  [ 行内标注 | 风险摘要 ]               │
│  ┌──────────┐│                                       │
│  │ 拖拽上传  ││  场景1: ...                           │
│  │ .txt/.docx││  场景2: [红色高亮] 不当内容            │
│  └──────────┘│  场景3: ...                           │
│              │                                       │
│  分析按钮     │  ───────────────────                  │
│              │  风险摘要                               │
│  ─────────── │  🔴 2处明确违规                         │
│  审核规则     │  🟡 3处潜在风险                         │
│  历史记录     │  🟢 5场无问题                          │
│  知识库       │                                       │
│              │                                       │
└──────────────┴───────────────────────────────────────┘
```

- Left column: 320px fixed width (controls, upload, navigation)
- Right column: fluid, contains results
- Gap: 24px

### Mobile (< 768px): Single column, stacked

Left column content collapses into a top bar. Results fill the screen. Tabs for inline vs summary.

### Component Placement

| Component | Gradio Component | Location |
|-----------|-----------------|----------|
| File upload | `gr.File(file_types=[".txt", ".docx"])` | Left panel, top |
| Analyze button | `gr.Button("开始分析", variant="primary")` | Left panel, below upload |
| Rule selector | `gr.CheckboxGroup` (8 risk categories) | Left panel, collapsible |
| Progress | `gr.Progress()` | Left panel, replaces button during analysis |
| Inline script | `gr.HighlightedText(color_map=...)` | Right panel, Tab 1 |
| Risk summary | `gr.Markdown` + `gr.JSON` | Right panel, Tab 2 |
| History list | `gr.Dropdown` or custom list | Left panel, collapsible |
| Batch files | `gr.File(file_count="multiple")` | Left panel, toggle single/batch |
| Rule editor | `gr.Code(language="json")` | Separate tab/accordion |
| Knowledge base | `gr.Markdown` + `gr.Accordion` | Separate tab/accordion |

## Interaction Patterns

### Upload -> Analyze Flow

1. User drops file (or clicks to browse)
2. File appears in upload area with filename and size
3. User clicks "开始分析"
4. Button disables, progress bar appears: "正在分析... 第1场/共8场"
5. Results appear in right panel (tab defaults to inline view)
6. Button re-enables, progress disappears

### Risk Display

**Inline annotated script** (`gr.HighlightedText`):
```python
gr.HighlightedText(
    value=[("场景1：夜晚，豪华别墅", None),
           ("主角开着一辆", None),
           ("限量版法拉利", "high"),
           ("驶入别墅", None),
           ("，炫耀般地展示", "medium"),
           ("他的财富", None)],
    color_map={"high": "#DC2626", "medium": "#D97706", "low": "#059669"},
    show_legend=True,
    combine_adjacent=True
)
```

**Risk summary** (`gr.Markdown`):
```
## 合规审查报告

**总体风险等级：** 🔴 高风险
**分析时间：** 2026-04-29 10:30:00
**剧本长度：** 12,345 字符

### 风险统计
| 等级 | 数量 | 占比 |
|------|------|------|
| 🔴 明确违规 | 2 | 15% |
| 🟡 潜在风险 | 3 | 23% |
| 🟢 无问题 | 8 | 62% |

### 违规详情
1. **[价值观导向]** 第2场：主角炫耀法拉利...
2. **[情节红线]** 第5场：反派未受惩罚...
```

### Empty State

Before any file is uploaded, the right panel shows:

```
📋 短剧合规预审工具

上传剧本文件，30秒内得到合规审查报告。

支持格式：.txt、.docx
审核规则：8类广电审核标准

[ 试试示例剧本 ]
```

The sample button loads a pre-built demo script so new users immediately see what the tool does.

## Gradio Theme Specification

```python
from gradio.themes.base import Base
from gradio.themes.utils import colors, fonts, sizes

class ComplianceTheme(Base):
    def __init__(self):
        super().__init__(
            primary_hue=colors.indigo,
            secondary_hue=colors.stone,
            neutral_hue=colors.stone,
            spacing_size=sizes.spacing_md,
            radius_size=sizes.radius_sm,  # Smaller radius, more professional
            text_size=sizes.text_md,
            font=(
                fonts.GoogleFont("Noto Sans SC"),
                "system-ui",
                "sans-serif",
            ),
            font_mono=(
                fonts.GoogleFont("IBM Plex Mono"),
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
```

Key decisions:
- `radius_sm` not `radius_md` or `radius_lg`. Smaller radii read as professional. Large bubbly radii read as AI demo.
- `block_shadow="none"`. Flat surfaces, no decorative shadows.
- `stone` neutral hue. Warm grays, not cool grays. Reads as "editorial" rather than "tech startup".

## AI Slop Prevention Checklist

These patterns will NOT appear in this tool:

- [x] No purple/violet gradient backgrounds
- [x] No 3-column feature grids with icon circles
- [x] No centered hero with "Unlock the power of..." copy
- [x] No decorative blobs or floating circles
- [x] No emoji as design elements (emoji only in data labels like 🔴🟡🟢)
- [x] No uniform large border-radius on everything
- [x] No cookie-cutter section rhythm
- [x] No generic Inter/Roboto as primary font

## Responsive Breakpoints

| Breakpoint | Layout | Left panel | Right panel |
|------------|--------|-----------|-------------|
| >= 1024px | Two-column | 320px fixed | Fluid |
| 768-1023px | Two-column | 260px fixed | Fluid |
| < 768px | Single column | Top bar | Full width |

## Motion

Minimal. This is a tool, not a portfolio site.

- Button hover: 150ms color transition
- Tab switch: instant (no animation)
- Results appear: fade-in 200ms
- Progress bar: Gradio default

No scroll-linked animations. No entrance animations. No decorative motion.
