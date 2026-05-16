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
    # 检查回答是否有效：空回答或无意义内容返回 0 分
    clean_answer = (answer or "").strip()
    if not clean_answer or len(clean_answer) < 2:
        evidence = clean_answer[:120] + "..." if clean_answer else "(无回答)"
        return {
            "score": 0.0,
            "evaluation": "未识别到有效回答",
            "improvement": "请确保麦克风正常工作，并给出完整的回答。",
            "evidence": evidence,
            "dimension_scores": {},
            "agent": agent_label,
            "phase": phase,
        }

    agent = _get_agent()
    if agent is None:
        a = (answer or "").strip()
        evidence = (a[:120] + "...") if len(a) > 120 else a
        return {
            "score": None,
            "evaluation": "",
            "improvement": "（未配置 LLM，无法生成优化建议）",
            "evidence": evidence,
            "dimension_scores": {},
            "agent": agent_label,
            "phase": phase,
        }
    resume_text = format_resume_for_prompt(resume)
    qtype = "technical" if (("technical" in (phase or "")) or ("技术" in (agent_label or ""))) else "behavioral"
    prompt = build_single_answer_eval_prompt(
        agent_label=agent_label,
        phase=phase,
        jd=jd,
        resume_text=resume_text,
        question=question,
        answer=answer,
        question_type=qtype,  # type: ignore[arg-type]
    )
    try:
        r = agent.run(prompt)
        data = _parse_json(r.content or "{}")
        imp = str(data.get("improvement", "")) or str(data.get("improvement_suggestion", "")) or ""
        score_val = data.get("score")
        if score_val is None:
            score_val = data.get("score_0_100")
        dim_scores = data.get("dimension_scores")
        dimension_scores = dim_scores if isinstance(dim_scores, dict) else {}
        evidence = str(data.get("evidence", "")).strip()
        if not evidence:
            a = (answer or "").strip()
            evidence = (a[:120] + "...") if len(a) > 120 else a
        return {
            # 逐题复盘字段（新口径）
            "score": float(score_val) if score_val is not None else None,
            "evaluation": str(data.get("evaluation", "")),
            "improvement": imp,
            "evidence": evidence,
            # 终局维度参考（非复盘字段）
            "dimension_scores": dimension_scores,
            "agent": agent_label,
            "phase": phase,
        }
    except Exception as e:
        return {
            "score": None,
            "evaluation": "",
            "improvement": "",
            "evidence": "",
            "dimension_scores": {},
            "agent": agent_label,
            "phase": phase,
        }
