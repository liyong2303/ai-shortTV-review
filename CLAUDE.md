# AI短剧合规预审工具 - Project Guide

## Project Overview

短剧合规预审工具: upload a drama script (.txt/.docx), call DeepSeek API for 8-category compliance analysis, output inline risk annotations + summary report.

**Stack:** Python 3.10+, Gradio 6.x, DeepSeek API (via OpenAI SDK), python-docx

**Run:**
```bash
pip install -e .
ai-shorttv
# or: python -m ai_shorttv
```
-> http://localhost:7860

## Project Structure

```
ai_shorttv/                     # Project root
├── pyproject.toml              # Build config + all tool settings
├── requirements.txt            # Pinned runtime deps (for non-pip users)
├── .pre-commit-config.yaml     # Git hook config
├── .gitignore
├── CLAUDE.md                   # This file
├── DESIGN.md                   # Design system spec
│
├── src/
│   └── ai_shorttv/             # Main package (src layout, PyPA recommended)
│       ├── __init__.py
│       ├── __main__.py         # python -m ai_shorttv entry
│       ├── app.py              # Gradio UI: build_app(), event bindings, formatting
│       ├── analyzer.py         # DeepSeek API call + JSON response parsing
│       ├── parser.py           # .txt/.docx script parsing (frozen dataclasses)
│       ├── prompts.py          # System/user prompt templates (8 compliance rules)
│       ├── theme.py            # ComplianceTheme custom Gradio theme + risk color constants
│       ├── config.py           # Environment config (API key, paths, limits)
│       ├── rules.py            # Rule CRUD: load/save/validate from JSON
│       ├── history.py          # Local JSON history records
│       └── sample.py           # Built-in demo script for "try sample" button
│
├── tests/                      # Test suite (mirrors src/ structure)
│   ├── __init__.py
│   ├── conftest.py             # Shared fixtures (if needed)
│   ├── test_parser.py
│   ├── test_analyzer.py
│   ├── test_rules.py
│   ├── test_history.py
│   ├── test_prompts.py
│   └── test_formatter.py
│
└── data/
    ├── rules.json              # Default 8-category compliance rules
    └── history/                # Analysis history (gitignored)
```

**Why src layout?** Prevents accidental imports from project root. Forces install-then-test. Required by modern build backends (hatchling). See https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/

**Data flow:** file upload -> parser.py -> analyzer.py -> (inline + summary) -> history.py

## Python Standards

### Toolchain (single source of truth: pyproject.toml)

| Tool | Purpose | Key settings |
|------|---------|-------------|
| **hatchling** | Build backend | src/ai_shorttv wheel package |
| **ruff** | Lint + format | E/W/F/I/UP/B/SIM/RUF rules, line-length=88 |
| **mypy** | Type check | strict mode, Python 3.10 target |
| **pytest** | Test runner | testpaths=tests, coverage >= 80% |

Run all checks:
```bash
ruff check src tests --fix      # lint
ruff format src tests            # format (replaces black)
python -m mypy src               # type check
pytest tests/ -v --cov=ai_shorttv  # test + coverage
```

### Type Hints (mandatory)

All public functions must have complete type hints. Use Python 3.10+ syntax:

```python
# Good: modern union syntax
def find_user(user_id: int) -> User | None: ...

# Good: generic containers
def list_orders(filters: dict[str, Any]) -> list[Order]: ...

# Bad: typing module for simple cases
def find_user(user_id: int) -> Optional[User]: ...  # use User | None
```

Use `from __future__ import annotations` in every file to enable forward references.

### Import Conventions

```python
# 1. Standard library
import json
import re
from pathlib import Path

# 2. Third-party
import gradio as gr
from loguru import logger
from openai import OpenAI

# 3. Package internals (absolute imports within ai_shorttv)
from ai_shorttv.config import DEEPSEEK_API_KEY
from ai_shorttv.prompts import build_system_prompt
```

- Use **absolute imports** (`from ai_shorttv.xxx import ...`) inside the package
- Never use relative imports (`from .xxx import ...`) for this project size
- ruff's isort rules enforce this automatically

### Naming

| Type | Convention | Example |
|------|-----------|---------|
| Package | snake_case | `ai_shorttv/` |
| Module | snake_case | `analyzer.py`, `rules.py` |
| Class | PascalCase | `Script`, `ComplianceTheme` |
| Function | snake_case | `parse_script`, `load_rules` |
| Constant | UPPER_SNAKE_CASE | `MAX_SCRIPT_CHARS`, `RISK_COLORS` |
| Private helper | _prefix | `_parse_response`, `_read_txt` |
| Type variable | PascalCase | `T`, `TResult` |

### Docstrings

Google style for public functions. One-line for trivial private helpers.

```python
def analyze_compliance(
    script_text: str,
    enabled_rules: list[dict] | None = None,
    progress: object | None = None,
) -> dict:
    """Analyze script compliance against enabled rules.

    Args:
        script_text: Raw script content.
        enabled_rules: Rule list to check. Uses all rules if None.
        progress: Gradio progress bar callback.

    Returns:
        Analysis result dict with scenes, overall_risk, risk_counts, summary.
    """
```

### Immutability

Prefer frozen dataclasses and new-object creation:

```python
# Good: frozen dataclass
@dataclass(frozen=True)
class Script:
    filename: str
    raw_text: str
    scenes: list[Scene]

# Bad: mutating input
def process(items: list[str]) -> list[str]:
    items.append("new")  # mutates caller's list!
    return items
```

### Error Handling

- Catch specific exceptions, never bare `except`
- Use loguru for logging
- User-facing errors in Chinese, technical errors in English logs

```python
try:
    result = json.loads(raw_content)
except json.JSONDecodeError as e:
    logger.warning("JSON parse failed: {}", e)
    return _error_result("AI返回格式异常，无法解析分析结果")
```

## Testing

- **Framework:** pytest
- **Coverage target:** >= 80% (enforced in pyproject.toml)
- **Location:** `tests/` directory, mirrors package structure
- **Naming:** `test_<module>.py`, class per concern, methods `test_<what>_<condition>`

```bash
pytest tests/ -v --cov=ai_shorttv --cov-report=term-missing
```

**Mocking conventions:**
- Mock external APIs (OpenAI) with `unittest.mock.patch` on the module that uses them
- Patch target must use the full dotted path: `@patch("ai_shorttv.analyzer.OpenAI")`
- Use `tmp_path` fixture for file system tests
- Use `pytest-mock` for the `mocker` fixture when convenient

## File Size Limits

- Functions: <= 50 lines
- Files: <= 500 lines
- Nesting: <= 4 levels

If a file exceeds 500 lines, extract a helper module within the package.

## Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DEEPSEEK_API_KEY` | Yes | - | DeepSeek API key |
| `DEEPSEEK_BASE_URL` | No | `https://api.deepseek.com` | API base URL |
| `DEEPSEEK_MODEL` | No | `deepseek-chat` | Model name |

### Key Constants (config.py)

| Constant | Value | Description |
|----------|-------|-------------|
| `MAX_SCRIPT_CHARS` | 50000 | Max script length in characters |
| `ANALYSIS_TIMEOUT` | 60 | API call timeout in seconds |
| `MAX_RETRIES` | 1 | Number of retries on API failure |

## Development Workflow

1. `pip install -e ".[dev]"` (first time, or after dependency changes)
2. Create feature branch: `feat/<feature-name>`
3. Write code following standards above
4. `pre-commit run --all-files` (or let hooks run on commit)
5. `pytest tests/ -v`
6. Commit with conventional format: `feat(scope): description`

## Commit Convention

```
<type>(<scope>): <subject>

<body>
```

Types: feat, fix, docs, style, refactor, test, chore

## Design Reference

See `DESIGN.md` for complete design system: colors, typography, layout, theme code, AI slop checklist.
