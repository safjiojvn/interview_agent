"""非技术面试官 Agent（Agno）：软实力题库与情景深挖。"""

from __future__ import annotations

from typing import Any

from app.services.llm_provider import LLM_NOT_CONFIGURED_HINT, try_create_deepseek_model
from app.services.question_sanitize import normalize_question_text, strip_leading_greeting
from app.services.resume_text import format_resume_for_prompt
from app.prompts.behavioral import (
    behavioral_agent_instructions,
    build_behavioral_polish_prompt,
    build_behavioral_scenario_prompt,
    build_transition_from_technical_prompt,
)

_behavioral_agents: dict[str, Any] = {}


def _normalize_pressure_mode(pressure_mode: str | None) -> str:
    mode = (pressure_mode or "normal").lower().strip()
    if mode not in {"gentle", "normal", "stress"}:
        return "normal"
    return mode


def _get_agent(pressure_mode: str = "normal") -> Any:
    mode = _normalize_pressure_mode(pressure_mode)
    cached = _behavioral_agents.get(mode)
    if cached is not None:
        return cached
    try:
        from agno.agent import Agent  # type: ignore
    except Exception:
        return None
    model = try_create_deepseek_model()
    if model is None:
        return None
    try:
        agent = Agent(
            name=f"BehavioralInterviewer-{mode}",
            model=model,
            instructions=(behavioral_agent_instructions(mode)),
            tools=[],
        )
        _behavioral_agents[mode] = agent
        return agent
    except Exception:
        return None


def get_behavioral_agent() -> Any:
    return _get_agent("normal")


def polish_rag_question(
    jd: str,
    resume: str | dict[str, Any],
    base_question: str,
    *,
    index_one_based: int,
    pressure_mode: str = "normal",
) -> str:
    mode = _normalize_pressure_mode(pressure_mode)
    agent = _get_agent(mode)
    resume_text = format_resume_for_prompt(resume)
    if agent is None:
        return normalize_question_text(base_question.strip())
    prompt = build_behavioral_polish_prompt(
        jd=jd,
        resume_text=resume_text,
        base_question=base_question,
        index_one_based=index_one_based,
    )
    try:
        r = agent.run(prompt)
        out = (r.content or "").strip() if r else ""
        return normalize_question_text(out or base_question.strip())
    except Exception:
        return normalize_question_text(base_question.strip())


def generate_scenario_question(
    jd: str,
    resume: str | dict[str, Any],
    history_text: str,
    *,
    story_index: int,
    within_story_turn: int,
    pressure_mode: str = "normal",
) -> str:
    mode = _normalize_pressure_mode(pressure_mode)
    agent = _get_agent(mode)
    if agent is None:
        raise RuntimeError(f"非技术面试官 Agent 不可用。{LLM_NOT_CONFIGURED_HINT}")
    resume_text = format_resume_for_prompt(resume)
    prompt = build_behavioral_scenario_prompt(
        jd=jd,
        resume_text=resume_text,
        history_text=history_text,
        story_index=story_index,
        within_story_turn=within_story_turn,
    )
    r = agent.run(prompt)
    out = (r.content or "").strip() if r and r.content else ""
    out = normalize_question_text(out)

    # 兜底：若模型仍输出了“刚才我们聊了…。”这类技术回指首句，裁掉首句避免与交接语重复。
    t = out.strip()
    markers = ("刚才", "此前", "我们聊了", "技术细节", "项目经验")
    head = t[:70]
    if any(m in head for m in markers):
        dot_idx = t.find("。")
        if 0 <= dot_idx < 90:
            rest = t[dot_idx + 1 :].strip()
            if rest:
                return rest
    return t


def transition_from_technical(jd: str, resume: str | dict[str, Any], *, pressure_mode: str = "normal") -> str:
    mode = _normalize_pressure_mode(pressure_mode)
    agent = _get_agent(mode)
    resume_text = format_resume_for_prompt(resume)
    if agent is None:
        return normalize_question_text(
            "技术部分先到这里。接下来由我从协作、沟通与学习等角度继续和你聊几句。"
        )
    prompt = build_transition_from_technical_prompt(jd=jd, resume_text=resume_text)
    try:
        r = agent.run(prompt)
        text = (r.content or "").strip() if r and r.content else ""
        if not text:
            return normalize_question_text(
                "技术部分先到这里。接下来由我从协作与软实力角度继续和你交流。"
            )
        # 若模型仍带出提问口吻，前面接一句中性过渡，避免与下一题拼接成「双题」
        if any(x in text for x in ("？", "?", "假设", "如果让你", "请描述", "请举例", "能否")):
            return normalize_question_text(
                "技术部分先到这里。接下来我们轻松聊聊工作中的协作与软性能力。"
            )
        return normalize_question_text(strip_leading_greeting(text))
    except Exception:
        return normalize_question_text(
            "技术部分先到这里。接下来由我从协作与软实力角度继续和你交流。"
        )
