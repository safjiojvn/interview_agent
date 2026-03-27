"""单题异步评估：候选人作答后后台生成简要评估与建议。"""

from __future__ import annotations

import json
from typing import Any

from app.services.llm_provider import try_create_deepseek_model
from app.services.resume_text import format_resume_for_prompt
from app.prompts.answer_eval import build_single_answer_eval_prompt, single_answer_eval_instructions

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
            instructions=single_answer_eval_instructions(),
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
    prompt = build_single_answer_eval_prompt(
        agent_label=agent_label,
        phase=phase,
        jd=jd,
        resume_text=resume_text,
        question=question,
        answer=answer,
    )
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
