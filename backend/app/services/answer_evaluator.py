"""单题异步评估：候选人作答后后台生成简要评估与建议。"""

from __future__ import annotations

import json
from typing import Any

from app.services.llm_provider import try_create_deepseek_model
from app.services.resume_text import format_resume_for_prompt

_answer_agent: Any = None


def _get_agent() -> Any:
    global _answer_agent
    if _answer_agent is not None:
        return _answer_agent
    try:
        from agno.agent import Agent  # type: ignore
    except Exception:
        return None
    model = try_create_deepseek_model()
    if model is None:
        return None
    try:
        _answer_agent = Agent(
            name="AnswerEvaluator",
            model=model,
            instructions="你是面试评估助手，只输出合法 JSON，不要 Markdown。",
            tools=[],
        )
        return _answer_agent
    except Exception:
        return None


def _parse_json(content: str) -> dict[str, Any]:
    raw = (content or "").strip()
    if raw.startswith("```json"):
        raw = raw[7:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    return json.loads(raw.strip())


def evaluate_single_answer_sync(
    *,
    question: str,
    answer: str,
    jd: str,
    resume: str | dict[str, Any],
    agent_label: str,
    phase: str,
) -> dict[str, Any]:
    agent = _get_agent()
    if agent is None:
        a = (answer or "").strip()
        tail = "..." if len(a) > 300 else ""
        return {
            "summary": "",
            "strengths": "",
            "gaps": "",
            "suggestions": "（未配置 LLM，跳过单题评估）",
            "score_0_100": None,
            "answer_summary": (a[:300] + tail) if a else "",
            "improvement_suggestion": "（未配置 LLM）",
            "eval_merge": "",
            "agent": agent_label,
            "phase": phase,
        }
    resume_text = format_resume_for_prompt(resume)
    prompt = f"""面试官类型：{agent_label}
环节：{phase}

岗位描述：
{jd[:1500]}

简历摘要：
{resume_text[:2000]}

问题：
{question}

你的回答：
{answer}

请输出 JSON（不要其他文字）。除复盘用字段外，仍需保留要点与建议：

写作口径要求：JSON 内所有文字字段的评价/建议必须面向第二人称“你/你的/你在...”，不要使用“候选人/面试者”作主语。
{{
  "summary": "回答要点概括（中文）",
  "strengths": "亮点",
  "gaps": "不足或风险点",
  "suggestions": "可操作的改进建议",
  "score_0_100": 本题 0-100 分,
  "answer_summary": "用户回答的简洁摘要（用于终局报告，1-3 句）",
  "improvement_suggestion": "针对本题的具体优化建议（可与 suggestions 互补，报告逐题展示用）",
  "eval_merge": "结合现场回答与上述判断的一句话综合结论"
}}"""
    try:
        r = agent.run(prompt)
        data = _parse_json(r.content or "{}")
        sug = str(data.get("suggestions", ""))
        imp = str(data.get("improvement_suggestion", "")) or sug
        return {
            "summary": str(data.get("summary", "")),
            "strengths": str(data.get("strengths", "")),
            "gaps": str(data.get("gaps", "")),
            "suggestions": sug,
            "score_0_100": float(data["score_0_100"]) if data.get("score_0_100") is not None else None,
            "answer_summary": str(data.get("answer_summary", "")),
            "improvement_suggestion": imp,
            "eval_merge": str(data.get("eval_merge", "")),
            "agent": agent_label,
            "phase": phase,
        }
    except Exception as e:
        a = (answer or "").strip()
        tail = "..." if len(a) > 300 else ""
        return {
            "summary": "",
            "strengths": "",
            "gaps": "",
            "suggestions": f"单题评估失败: {e}",
            "score_0_100": None,
            "answer_summary": (a[:300] + tail) if a else "",
            "improvement_suggestion": "",
            "eval_merge": "",
            "agent": agent_label,
            "phase": phase,
        }
