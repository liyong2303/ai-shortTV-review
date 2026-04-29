from __future__ import annotations

import json
import re
from typing import Generator

from loguru import logger
from openai import OpenAI

from ai_shorttv.config import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_BASE_URL,
    DEEPSEEK_MODEL,
    MAX_RETRIES,
    SCENE_ANALYSIS_TIMEOUT,
)
from ai_shorttv.history import load_scene_cache, save_scene_cache
from ai_shorttv.parser import Script
from ai_shorttv.prefilter import prefilter_scene
from ai_shorttv.prompts import (
    DEFAULT_RULES,
    build_scene_system_prompt,
    build_user_prompt,
)


def analyze_scene(
    scene_num: int,
    scene_content: str,
    enabled_rules: list[dict] | None = None,
) -> dict:
    """Analyze a single scene for compliance risks via DeepSeek API.

    Args:
        scene_num: Scene number for the result.
        scene_content: Text content of the scene.
        enabled_rules: Rules to check. Uses all if None.

    Returns:
        Scene result dict with scene_number and risks, or error dict.
    """
    client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

    system_prompt = build_scene_system_prompt(enabled_rules)
    user_prompt = build_user_prompt(scene_content)

    last_error: Exception | None = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                timeout=SCENE_ANALYSIS_TIMEOUT,
            )

            raw_content = response.choices[0].message.content or ""
            parsed = _parse_response(raw_content)

            if parsed.get("error"):
                return parsed

            parsed["scene_number"] = scene_num
            return parsed

        except Exception as e:
            last_error = e
            logger.warning(
                "场景 {} 分析失败（尝试 {}/{}）: {}",
                scene_num,
                attempt + 1,
                MAX_RETRIES + 1,
                str(e),
            )
            if attempt < MAX_RETRIES:
                continue

    error_msg = _classify_error(last_error)
    return _scene_error_result(scene_num, error_msg)


def analyze_compliance(
    script: Script,
    enabled_rules: list[dict] | None = None,
    progress: object | None = None,
) -> Generator[dict, None, None]:
    """Analyze script compliance scene by scene, yielding merged results.

    Args:
        script: Parsed Script object with scenes.
        enabled_rules: List of rule dicts to check. Uses all if None.
        progress: Gradio progress bar callback.

    Yields:
        Merged analysis result dict after each scene completes.
    """
    scenes = script.scenes
    total = len(scenes)
    scene_results: list[dict] = []
    skipped = 0
    rule_ids = sorted(
        r["id"] for r in (enabled_rules or DEFAULT_RULES)
    )

    if not scenes:
        yield _error_result("剧本没有可分析的场景")
        return

    for i, scene in enumerate(scenes):
        if not prefilter_scene(scene.content, enabled_rules):
            skipped += 1
            result: dict = {
                "scene_number": scene.scene_num,
                "risks": [],
                "skipped": True,
            }
            scene_results.append(result)
            if progress:
                progress(
                    (i + 1) / total,
                    desc=f"第{i + 1}场/共{total}场（跳过{skipped}场安全场景）",
                )
            yield merge_scene_results(scene_results, total)
            continue

        cached = load_scene_cache(scene.content, rule_ids)
        if cached is not None:
            cached["scene_number"] = scene.scene_num
            cached["cached"] = True
            scene_results.append(cached)
            if progress:
                progress(
                    (i + 1) / total,
                    desc=f"第{i + 1}场/共{total}场（命中缓存）",
                )
            yield merge_scene_results(scene_results, total)
            continue

        if progress:
            progress(
                (i + 1) / total,
                desc=f"正在分析第{i + 1}场/共{total}场",
            )

        try:
            result = analyze_scene(
                scene_num=scene.scene_num,
                scene_content=scene.content,
                enabled_rules=enabled_rules,
            )
        except Exception as e:
            logger.error("场景 {} 分析异常: {}", scene.scene_num, e)
            result = _scene_error_result(
                scene.scene_num, f"分析异常: {e}"
            )

        scene_results.append(result)

        if not result.get("error"):
            save_scene_cache(scene.content, rule_ids, result)

        yield merge_scene_results(scene_results, total)


def merge_scene_results(
    scene_results: list[dict], total_scenes: int
) -> dict:
    """Merge per-scene analysis results into a full report structure.

    Args:
        scene_results: List of per-scene result dicts.
        total_scenes: Total number of scenes in the script.

    Returns:
        Merged result dict compatible with the full-analysis schema.
    """
    high_count = 0
    medium_count = 0
    low_count = 0
    has_partial = False
    valid_scenes: list[dict] = []

    for r in scene_results:
        if r.get("error"):
            has_partial = True
            valid_scenes.append(
                {
                    "scene_number": r.get("scene_number", 0),
                    "risks": [],
                    "error": True,
                    "error_message": r.get("error_message", ""),
                }
            )
            continue

        valid_scenes.append(r)
        for risk in r.get("risks", []):
            level = risk.get("level", "low")
            if level == "high":
                high_count += 1
            elif level == "medium":
                medium_count += 1
            else:
                low_count += 1

    if high_count > 0:
        overall = "high"
    elif medium_count > 0:
        overall = "medium"
    else:
        overall = "low"

    analyzed = len(scene_results)
    summary_parts = [f"共{total_scenes}场，已分析{analyzed}场"]
    if high_count:
        summary_parts.append(f"发现{high_count}个高风险")
    if medium_count:
        summary_parts.append(f"{medium_count}个中风险")
    if not high_count and not medium_count:
        summary_parts.append("未发现合规风险")

    result: dict = {
        "scenes": valid_scenes,
        "overall_risk": overall,
        "summary": "，".join(summary_parts),
        "risk_counts": {
            "high": high_count,
            "medium": medium_count,
            "low": low_count,
        },
    }
    if has_partial:
        result["partial"] = True

    return result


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


def _classify_error(error: Exception | None) -> str:
    """Classify an API error into a user-friendly Chinese message."""
    if not error:
        return "分析失败"
    msg = str(error).lower()
    if "timeout" in msg:
        return "分析超时，请稍后重试"
    if "api_key" in msg or "auth" in msg:
        return "API密钥无效，请检查DEEPSEEK_API_KEY环境变量"
    if "rate" in msg:
        return "API调用频率超限，请稍后重试"
    return f"分析失败: {error}"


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


def _scene_error_result(scene_num: int, message: str) -> dict:
    """Build an error result for a single scene.

    Args:
        scene_num: Scene number that failed.
        message: Error description.

    Returns:
        Scene-level error dict with scene_number and error flag.
    """
    return {
        "scene_number": scene_num,
        "risks": [],
        "error": True,
        "error_message": message,
    }
