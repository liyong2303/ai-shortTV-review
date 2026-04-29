from __future__ import annotations

import json
import re

from loguru import logger
from openai import OpenAI

from config import ANALYSIS_TIMEOUT, DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, MAX_RETRIES
from prompts import build_system_prompt, build_user_prompt


def analyze_compliance(
    script_text: str,
    enabled_rules: list[dict] | None = None,
    progress=None,
) -> dict:
    if progress:
        progress(0.1, desc="正在调用AI分析...")

    client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

    system_prompt = build_system_prompt(enabled_rules)
    user_prompt = build_user_prompt(script_text)

    last_error = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            if progress:
                progress(0.3, desc=f"正在分析剧本...（尝试 {attempt + 1}）")

            response = client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                timeout=ANALYSIS_TIMEOUT,
            )

            raw_content = response.choices[0].message.content or ""

            if progress:
                progress(0.8, desc="正在解析分析结果...")

            return _parse_response(raw_content)

        except Exception as e:
            last_error = e
            logger.warning("分析请求失败（尝试 {}/{}）: {}", attempt + 1, MAX_RETRIES + 1, str(e))
            if attempt < MAX_RETRIES:
                continue

    error_msg = f"分析失败: {str(last_error)}"
    if "timeout" in str(last_error).lower():
        error_msg = "分析超时，请稍后重试或缩短剧本内容"
    elif "api_key" in str(last_error).lower() or "auth" in str(last_error).lower():
        error_msg = "API密钥无效，请检查DEEPSEEK_API_KEY环境变量"
    elif "rate" in str(last_error).lower():
        error_msg = "API调用频率超限，请稍后重试"

    return _error_result(error_msg)


def _parse_response(raw_content: str) -> dict:
    try:
        return json.loads(raw_content)
    except json.JSONDecodeError:
        pass

    json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw_content, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except json.JSONDecodeError:
            pass

    brace_match = re.search(r"\{.*\}", raw_content, re.DOTALL)
    if brace_match:
        try:
            return json.loads(brace_match.group(0))
        except json.JSONDecodeError:
            pass

    return _error_result("AI返回格式异常，无法解析分析结果。请重试。")


def _error_result(message: str) -> dict:
    return {
        "scenes": [],
        "overall_risk": "low",
        "summary": message,
        "risk_counts": {"high": 0, "medium": 0, "low": 0},
        "error": True,
        "error_message": message,
    }
