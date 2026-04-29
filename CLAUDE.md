# AI短剧合规预审工具 - 开发规范

## 项目概述

短剧合规预审工具：上传剧本文件（.txt/.docx），调用 DeepSeek API 进行8类合规风险分析，输出行内标注 + 风险摘要双报告。

**技术栈：** Python 3.10+, Gradio 6.x, DeepSeek API (OpenAI SDK 兼容), python-docx

**启动：**
```bash
pip install -e .
ai-shorttv
# 或: python -m ai_shorttv
```
访问 http://localhost:7860

## 项目结构

```
ai_shorttv/                     # 项目根目录
├── pyproject.toml              # 构建配置 + 所有工具设置
├── requirements.txt            # 运行时依赖
├── .pre-commit-config.yaml     # Git 钩子配置
├── .gitignore
├── CLAUDE.md                   # 本文件（开发规范）
├── DESIGN.md                   # 设计系统规范
│
├── src/
│   └── ai_shorttv/             # 主包（src 布局，PyPA 推荐）
│       ├── __init__.py
│       ├── __main__.py         # python -m ai_shorttv 入口
│       ├── app.py              # Gradio UI：页面组装、事件绑定、格式化
│       ├── analyzer.py         # DeepSeek API 调用 + JSON 响应解析
│       ├── parser.py           # .txt/.docx 剧本解析（frozen dataclass）
│       ├── prompts.py          # 系统/用户 Prompt 模板（8类审核规则）
│       ├── theme.py            # ComplianceTheme 自定义主题 + 风险色常量
│       ├── config.py           # 环境配置（API Key、路径、限制）
│       ├── rules.py            # 规则增删改查：加载/保存/校验 JSON
│       ├── history.py          # 本地 JSON 历史记录
│       └── sample.py           # 内置示例剧本
│
├── tests/                      # 测试套件
│   ├── __init__.py
│   ├── test_parser.py          # 剧本解析、编码、场景拆分
│   ├── test_analyzer.py        # API 调用 Mock、JSON 降级解析
│   ├── test_rules.py           # 规则校验、加载/保存
│   ├── test_history.py         # 历史记录 CRUD
│   ├── test_prompts.py         # Prompt 生成
│   └── test_formatter.py       # 行内标注/摘要格式化
│
└── data/
    ├── rules.json              # 默认8类审核规则
    └── history/                # 分析历史（已 gitignore）
```

**为什么用 src 布局？** 防止从项目根目录意外导入未安装的包。强制先安装再测试。现代构建后端（hatchling）推荐。详见 https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/

**数据流：** 文件上传 -> parser.py -> analyzer.py -> (行内标注 + 摘要) -> history.py

## Python 编码规范

### 工具链（统一配置在 pyproject.toml）

| 工具 | 用途 | 关键设置 |
|------|------|---------|
| **hatchling** | 构建后端 | src/ai_shorttv wheel 包 |
| **ruff** | 代码检查 + 格式化 | E/W/F/I/UP/B/SIM/RUF 规则, line-length=88 |
| **mypy** | 类型检查 | strict 模式, Python 3.10 |
| **pytest** | 测试框架 | testpaths=tests, coverage >= 80% |

一键检查：
```bash
ruff check src tests --fix         # 代码检查
ruff format src tests               # 格式化（替代 black）
python -m mypy src                  # 类型检查
pytest tests/ -v --cov=ai_shorttv   # 测试 + 覆盖率
```

### 类型提示（强制）

所有公开函数必须有完整类型提示，使用 Python 3.10+ 语法：

```python
# 正确：现代联合语法
def find_user(user_id: int) -> User | None: ...

# 正确：泛型容器
def list_orders(filters: dict[str, Any]) -> list[Order]: ...

# 错误：简单场景用 typing 模块
def find_user(user_id: int) -> Optional[User]: ...  # 用 User | None
```

每个文件头部使用 `from __future__ import annotations` 启用前向引用。

### 导入规范

```python
# 1. 标准库
import json
import re
from pathlib import Path

# 2. 第三方库
import gradio as gr
from loguru import logger
from openai import OpenAI

# 3. 包内模块（绝对导入）
from ai_shorttv.config import DEEPSEEK_API_KEY
from ai_shorttv.prompts import build_system_prompt
```

- 包内使用**绝对导入**（`from ai_shorttv.xxx import ...`）
- 不使用相对导入（`from .xxx import ...`）
- ruff 的 isort 规则自动强制执行

### 命名规范

| 类型 | 规范 | 示例 |
|------|------|------|
| 包 | snake_case | `ai_shorttv/` |
| 模块 | snake_case | `analyzer.py`, `rules.py` |
| 类 | PascalCase | `Script`, `ComplianceTheme` |
| 函数 | snake_case | `parse_script`, `load_rules` |
| 常量 | UPPER_SNAKE_CASE | `MAX_SCRIPT_CHARS`, `RISK_COLORS` |
| 私有辅助函数 | _前缀 | `_parse_response`, `_read_txt` |
| 类型变量 | PascalCase | `T`, `TResult` |

### 文档字符串

公开函数使用 Google 风格。私有辅助函数一行即可。

```python
def analyze_compliance(
    script_text: str,
    enabled_rules: list[dict] | None = None,
    progress: object | None = None,
) -> dict:
    """根据启用的规则分析剧本合规性。

    Args:
        script_text: 原始剧本内容。
        enabled_rules: 要检查的规则列表，None 则使用全部。
        progress: Gradio 进度条回调。

    Returns:
        分析结果字典，包含 scenes, overall_risk, risk_counts, summary。
    """
```

### 不可变性

优先使用 frozen dataclass 和创建新对象：

```python
# 正确：frozen dataclass
@dataclass(frozen=True)
class Script:
    filename: str
    raw_text: str
    scenes: list[Scene]

# 错误：修改入参
def process(items: list[str]) -> list[str]:
    items.append("new")  # 修改了调用方的列表！
    return items
```

### 错误处理

- 捕获具体异常，禁止裸 `except`
- 使用 loguru 记录日志
- 用户侧错误用中文，技术日志用英文

```python
try:
    result = json.loads(raw_content)
except json.JSONDecodeError as e:
    logger.warning("JSON parse failed: {}", e)
    return _error_result("AI返回格式异常，无法解析分析结果")
```

## 测试规范

- **框架：** pytest
- **覆盖率目标：** >= 80%（pyproject.toml 强制执行）
- **位置：** `tests/` 目录，与包结构对应
- **命名：** `test_<模块>.py`，按关注点分测试类，方法名 `test_<什么>_<条件>`

```bash
pytest tests/ -v --cov=ai_shorttv --cov-report=term-missing
```

**Mock 规范：**
- Mock 外部 API（OpenAI）时，patch 目标必须使用完整路径：`@patch("ai_shorttv.analyzer.OpenAI")`
- 文件系统测试使用 `tmp_path` fixture
- 便捷场景可使用 `pytest-mock` 的 `mocker` fixture

## 文件大小限制

- 函数：<= 50 行
- 文件：<= 500 行
- 嵌套：<= 4 层

超过 500 行时，在包内提取辅助模块。

## 配置

### 环境变量

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `DEEPSEEK_API_KEY` | 是 | - | DeepSeek API 密钥 |
| `DEEPSEEK_BASE_URL` | 否 | `https://api.deepseek.com` | API 基础 URL |
| `DEEPSEEK_MODEL` | 否 | `deepseek-chat` | 模型名称 |

### 关键常量（config.py）

| 常量 | 值 | 说明 |
|------|---|------|
| `MAX_SCRIPT_CHARS` | 50000 | 剧本最大字符数 |
| `ANALYSIS_TIMEOUT` | 60 | API 调用超时（秒） |
| `MAX_RETRIES` | 1 | API 失败重试次数 |

## 开发工作流

1. `pip install -e ".[dev]"`（首次或依赖变更后）
2. 创建功能分支：`feat/<功能名>`
3. 按上述规范编写代码
4. `pre-commit run --all-files`（或让钩子在提交时自动运行）
5. `pytest tests/ -v`
6. 按约定格式提交：`feat(scope): 描述`

## 提交规范

```
<type>(<scope>): <subject>

<body>
```

类型：feat, fix, docs, style, refactor, test, chore

## 设计参考

详见 `DESIGN.md`：色彩系统、排版、布局、主题代码、AI 糊弄检查清单。
