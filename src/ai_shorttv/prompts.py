from __future__ import annotations

DEFAULT_RULES: list[dict[str, str]] = [
    {
        "id": "values",
        "name": "价值观导向",
        "description": "拜金炫富、低俗擦边、宣扬不良价值观",
    },
    {
        "id": "violence",
        "name": "暴力血腥",
        "description": "过度暴力描写、血腥画面暗示",
    },
    {
        "id": "superstition",
        "name": "封建迷信",
        "description": "宣扬封建迷信思想",
    },
    {
        "id": "pornography",
        "name": "涉黄涉赌",
        "description": "色情暗示、赌博情节",
    },
    {
        "id": "history",
        "name": "历史人物",
        "description": "不当塑造历史人物形象",
    },
    {
        "id": "redline",
        "name": "情节红线",
        "description": "反派未受惩罚、美化违法犯罪",
    },
    {
        "id": "minor",
        "name": "未成年人保护",
        "description": "不当涉及未成年人的情节",
    },
    {
        "id": "payment",
        "name": "付费合规",
        "description": "诱导消费、虚假宣传",
    },
]


def build_system_prompt(
    enabled_rules: list[dict[str, str]] | None = None,
) -> str:
    """Build the system prompt for compliance analysis.

    Args:
        enabled_rules: Rules to include. Defaults to DEFAULT_RULES.

    Returns:
        Complete system prompt string for the LLM.
    """
    rules = enabled_rules or DEFAULT_RULES
    rules_text = "\n".join(
        f"{i + 1}. {r['name']}：{r['description']}"
        for i, r in enumerate(rules)
    )

    return f"""你是一位微短剧审核专家，精通广电总局微短剧审核标准。
请逐场审查以下剧本，标注可能违反审核标准的内容。

审核重点：
{rules_text}

风险等级：
- high（明确违规）：明确违反审核标准，必须修改
- medium（潜在风险）：可能踩线，建议修改
- low（无问题）：未检测到问题

请严格按照以下JSON格式输出，不要输出任何其他内容：
{{
  "scenes": [
    {{
      "scene_number": 1,
      "risks": [
        {{
          "type": "价值观导向",
          "level": "high",
          "content": "原文台词或情节描述",
          "regulation": "违反的具体条款或审核标准",
          "suggestion": "具体的修改建议"
        }}
      ]
    }}
  ],
  "overall_risk": "high",
  "summary": "总体风险评估，包含主要风险点和修改方向",
  "risk_counts": {{
    "high": 0,
    "medium": 0,
    "low": 0
  }}
}}

要求：
1. 每个风险点的content必须引用原文，不要概括
2. regulation必须说明违反了哪条审核标准
3. suggestion必须是具体的修改建议，不要说"建议修改"
4. 如果某个场景没有问题，risks数组为空即可
5. overall_risk只能取high/medium/low
6. 只输出JSON，不要输出解释"""


def build_scene_system_prompt(
    enabled_rules: list[dict[str, str]] | None = None,
) -> str:
    """Build the system prompt for single-scene compliance analysis.

    Args:
        enabled_rules: Rules to include. Defaults to DEFAULT_RULES.

    Returns:
        System prompt for analyzing a single scene.
    """
    rules = enabled_rules or DEFAULT_RULES
    rules_text = "\n".join(
        f"{i + 1}. {r['name']}：{r['description']}"
        for i, r in enumerate(rules)
    )

    return f"""你是一位微短剧审核专家，精通广电总局微短剧审核标准。
请审查以下单个场景，标注可能违反审核标准的内容。

审核重点：
{rules_text}

风险等级：
- high（明确违规）：明确违反审核标准，必须修改
- medium（潜在风险）：可能踩线，建议修改
- low（无问题）：未检测到问题

请严格按照以下JSON格式输出，不要输出任何其他内容：
{{
  "scene_number": 1,
  "risks": [
    {{
      "type": "价值观导向",
      "level": "high",
      "content": "原文台词或情节描述",
      "regulation": "违反的具体条款或审核标准",
      "suggestion": "具体的修改建议"
    }}
  ]
}}

要求：
1. 每个风险点的content必须引用原文，不要概括
2. regulation必须说明违反了哪条审核标准
3. suggestion必须是具体的修改建议，不要说"建议修改"
4. 如果该场景没有问题，risks数组为空即可
5. 只输出JSON，不要输出解释"""


def build_user_prompt(script_text: str) -> str:
    """Build the user prompt containing the script to analyze."""
    return f"请审查以下剧本：\n\n{script_text}"
