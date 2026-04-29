# AI短剧合规预审工具

上传剧本文件（.txt/.docx），30秒内得到合规审查报告。基于 DeepSeek 大模型，覆盖8类广电审核标准，输出行内风险标注 + 摘要报告。

## 功能特性

- 双格式支持：.txt 纯文本 / .docx Word 文档
- 8类审核规则：价值观导向、暴力血腥、封建迷信、涉黄涉赌、历史人物、情节红线、未成年人保护、付费合规
- 双视图输出：行内风险高亮标注 + 结构化风险摘要
- 可视化风险等级：🔴 明确违规 / 🟡 潜在风险 / 🟢 无问题
- 自定义规则：内置 JSON 规则编辑器，支持增删改查
- 历史记录：自动保存每次分析结果，可回溯查看
- 示例剧本：内置示例，一键体验

### v1.0 新增

- **逐场实时显示**：场景逐个分析，每完成一场立即更新结果，无需等待全部完成
- **分析进度细化**：进度条显示"第3场/共8场"，不再只是模糊的"正在分析"
- **超长剧本自动分段**：超过 50000 字的剧本不再拒绝，自动按场景拆分分段分析后合并结果；单场超过 30000 字自动按段落拆分
- **错误恢复**：单场分析失败时不丢失已完成场景的结果，标记 `partial` 继续返回部分结果
- **报告导出**：支持 PDF 和 Word 导出，包含风险统计表、逐场详情（高风险红色标注）、签字栏、生成时间
- **智能预过滤**：基于关键词的场景预筛，无风险关键词的场景自动跳过 API 调用，节省 30-50% 分析成本
- **结果缓存**：相同内容 + 相同规则的场景自动命中缓存，重复分析零 API 调用

## 项目架构

```
ai_shorttv/
├── src/ai_shorttv/             # 主代码包
│   ├── app.py                  # Gradio UI 入口，页面组装与事件绑定
│   ├── analyzer.py             # 调用 DeepSeek API，解析 JSON 结果
│   ├── parser.py               # 解析 .txt/.docx，提取场景结构
│   ├── prompts.py              # Prompt 模板（8类审核规则）
│   ├── theme.py                # 自定义 Gradio 主题 + 风险色定义
│   ├── config.py               # 环境变量与常量配置
│   ├── rules.py                # 审核规则加载/保存/校验
│   ├── history.py              # 本地历史记录管理
│   └── sample.py               # 内置示例剧本
├── tests/                      # 测试套件（64 个用例，91% 覆盖率）
├── data/
│   ├── rules.json              # 默认8类审核规则
│   └── history/                # 分析历史（自动生成）
├── pyproject.toml              # 构建与工具配置
├── requirements.txt            # 运行时依赖
├── DESIGN.md                   # 设计系统规范
└── CLAUDE.md                   # 开发规范
```

**数据流：**

```
用户上传剧本
    ↓
parser.py  ──→  解析文件，提取场景结构（Script → Scene → ScriptPart）
    ↓
analyzer.py ──→ 调用 DeepSeek API，逐场审查合规风险
    ↓
app.py     ──→ 格式化输出（行内标注 + 风险摘要）
    ↓
history.py ──→ 保存分析记录到本地 JSON
```

## 快速开始

### 1. 环境要求

- Python >= 3.10
- DeepSeek API Key（[获取地址](https://platform.deepseek.com/)）

### 2. 安装

```bash
# 克隆项目
git clone <repo-url>
cd ai_shorttv

# 安装（开发模式，推荐）
pip install -e .

# 或仅安装运行时依赖
pip install -r requirements.txt
```

### 3. 配置

设置 DeepSeek API Key 环境变量：

```bash
# Windows CMD
set DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx

# Windows PowerShell
$env:DEEPSEEK_API_KEY = "sk-xxxxxxxxxxxxxxxx"

# Linux / macOS
export DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx
```

可选配置：

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | API 地址（可替换为兼容接口） |
| `DEEPSEEK_MODEL` | `deepseek-chat` | 模型名称 |

### 4. 启动

```bash
# 方式一：命令行入口（需 pip install -e .）
ai-shorttv

# 方式二：模块方式运行
python -m ai_shorttv

# 方式三：直接运行（开发时）
python src/ai_shorttv/app.py
```

启动后浏览器访问 http://localhost:7860

### 5. 使用

1. 点击 **「试试示例剧本」** 快速体验，或上传自己的 .txt/.docx 剧本文件
2. 勾选需要启用的审核规则（默认全选）
3. 点击 **「开始分析」**
4. 在右侧查看结果：
   - **行内标注** 标签页：剧本原文中风险片段高亮显示
   - **风险摘要** 标签页：结构化审查报告

## 开发

### 安装开发依赖

```bash
pip install -e ".[dev]"
```

### 运行测试

```bash
pytest tests/ -v

# 带覆盖率报告
pytest tests/ -v --cov=ai_shorttv --cov-report=term-missing
```

### 代码检查与格式化

```bash
ruff check src tests --fix     # 代码检查 + 自动修复
ruff format src tests           # 格式化
python -m mypy src              # 类型检查
```

### Pre-commit 钩子

```bash
pre-commit install
# 此后每次 git commit 自动运行 ruff 检查和格式化
```

## 技术栈

| 组件 | 技术 | 说明 |
|------|------|------|
| 前端框架 | Gradio 6.x | Python Web UI，零前端代码 |
| LLM 接口 | DeepSeek API | 通过 OpenAI SDK 兼容调用 |
| 文档解析 | python-docx | 保留场景结构/角色名/对白/舞台指示 |
| 日志 | loguru | 结构化日志，零配置 |
| 构建后端 | hatchling | 现代 Python 打包 |
| 代码检查 | ruff | 替代 flake8 + black + isort |
| 类型检查 | mypy | strict 模式 |
| 测试 | pytest + pytest-cov | 64 用例，91% 覆盖率 |

## 审核规则

内置8类广电审核标准：

| 规则 | 说明 |
|------|------|
| 价值观导向 | 拜金炫富、低俗擦边、宣扬不良价值观 |
| 暴力血腥 | 过度暴力描写、血腥画面暗示 |
| 封建迷信 | 宣扬封建迷信思想 |
| 涉黄涉赌 | 色情暗示、赌博情节 |
| 历史人物 | 不当塑造历史人物形象 |
| 情节红线 | 反派未受惩罚、美化违法犯罪 |
| 未成年人保护 | 不当涉及未成年人的情节 |
| 付费合规 | 诱导消费、虚假宣传 |

规则支持自定义：在界面左侧展开 **「审核规则编辑器」**，编辑 JSON 后点击保存。

## 许可证

私有项目，未授权禁止使用。
