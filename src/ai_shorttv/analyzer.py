from __future__ import annotations

import json
import re

from loguru import logger
from openai import OpenAI

from ai_shorttv.config import ANALYSIS_TIMEOUT, DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, MAX_RETRIES
from ai_shorttv.prompts import build_system_prompt, build_user_prompt


def analyze_compliance(
    script_text: str,
    enabled_rules: list[dict] | None = None,
    progress: object | None = None,
) -> dict:
    """Analyze script compliance against enabled rules via DeepSeek API.

    Args:
        script_text: Raw script content to analyze.
        enabled_rules: List of rule dicts to check. Uses all rules if None.
        progress: Gradio progress bar callback.

    Returns:
        Analysis result dict with keys: scenes, overall_risk, risk_counts,
        summary. On error, includes 'error': True and 'error_message'.
    """
    if progress:
        progress(0.1, desc="正在调用AI分析...")

    client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

    system_prompt = build_system_prompt(enabled_rules)
    user_prompt = build_user_prompt(script_text)

    last_error: Exception | None = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            if progress:
                progress(
                    0.3, desc=f"正在分析剧本...（尝试 {attempt + 1}）"
                )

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
            logger.warning(
                "分析请求失败（尝试 {}/{}）: {}",
                attempt + 1,
                MAX_RETRIES + 1,
                str(e),
            )
            if attempt < MAX_RETRIES:
                continue

    error_msg = f"分析失败: {last_error}"
    if last_error and "timeout" in str(last_error).lower():
        error_msg = "分析超时，请稍后重试或缩短剧本内容"
    elif last_error and (
        "api_key" in str(last_error).lower()
        or "auth" in str(last_error).lower()
    ):
        error_msg = "API密钥无效，请检查DEEPSEEK_API_KEY环境变量"
    elif last_error and "rate" in str(last_error).lower():
        error_msg = "API调用频率超限，请稍后重试"

    return _error_result(error_msg)


def _parse_response(raw_content: str) -> dict:
    """Parse LLM response, trying multiple JSON extraction strategies.

    Args:
        raw_content: Raw text from LLM response.

    Returns:
        Parsed analysis dict, or error result if all strategies fail.
    """
    try:
        return json.loads(raw_content)
    except json.JSONDecodeError:
        pass

    json_match = re.search(
        r"```(?:json)?\s*(\{.*?\})\s*```", raw_content, re.DOTALL
    )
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
    """Build a standardized error result dict.

    Args:
        message: User-facing error message in Chinese.

    Returns:
        Error result dict compatible with the normal analysis schema.
    """
    return {
        "scenes": [],
        "overall_risk": "low",
        "summary": message,
        "risk_counts": {"high": 0, "medium": 0, "low": 0},
        "error": True,
        "error_message": message,
    }
