"""技术面试官 Agent（Agno）：技术 RAG 题与项目深挖追问。"""

from __future__ import annotations

import re
from typing import Any

from app.services.llm_provider import try_create_deepseek_model
from app.services.question_sanitize import normalize_question_text
from app.services.resume_text import format_resume_for_prompt
from app.prompts.technical import (
    build_opening_message_prompt,
    build_project_grilling_prompt,
    build_tech_stack_question_prompt,
    build_technical_polish_prompt,
    technical_agent_instructions,
)

_technical_agents: dict[str, Any] = {}

_FOLLOWUP_LINE = re.compile(r"^FOLLOWUP:\s*([01])\s*$", re.IGNORECASE)


def _parse_grilling_model_output(raw: str) -> tuple[str, bool | None]:
    """首行 FOLLOWUP:0|1 表示是否承接上一轮同一项目追问；无标记则 (正文, None)。"""
    text = (raw or "").strip()
    if not text:
        return "", None
    lines = [ln.rstrip() for ln in text.splitlines()]
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines:
        return "", None
    m = _FOLLOWUP_LINE.match(lines[0].strip())
    if not m:
        return normalize_question_text(text), None
    follows = m.group(1) == "1"
    body = "\n".join(lines[1:]).strip()
    return normalize_question_text(body), follows

# 会话第一题（自我介绍），与开场白拼接后返回给客户端
SELF_INTRO_PROMPT = (
    "请先做一个简短的自我介绍，可以包括你的教育背景、主要工作经历，"
    "以及与应聘方向相关的技能与项目经验。"
)


def _normalize_pressure_mode(pressure_mode: str | None) -> str:
    mode = (pressure_mode or "normal").lower().strip()
    if mode not in {"gentle", "normal", "stress"}:
        return "normal"
    return mode


def _get_agent(pressure_mode: str = "normal") -> Any:
    mode = _normalize_pressure_mode(pressure_mode)
    cached = _technical_agents.get(mode)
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
            name=f"TechnicalInterviewer-{mode}",
            model=model,
            instructions=(technical_agent_instructions(mode)),
            tools=[],
        )
        _technical_agents[mode] = agent
        return agent
    except Exception:
        return None


def get_technical_agent() -> Any:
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

    prompt = build_technical_polish_prompt(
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


def generate_tech_stack_question(
    jd: str,
    resume: str | dict[str, Any],
    tech_keywords: list[str],
    *,
    index_one_based: int,
    pressure_mode: str = "normal",
) -> str:
    """题库不足时的兜底：基于技术栈关键词生成一题通用技术题。"""
    mode = _normalize_pressure_mode(pressure_mode)
    agent = _get_agent(mode)
    resume_text = format_resume_for_prompt(resume)
    kw_txt = "、".join([k for k in tech_keywords if k]) if tech_keywords else ""
    if not kw_txt:
        kw_txt = "后端技术栈"

    # 无模型时仍保证流程不中断：给一个确定性的通用题干。
    if agent is None:
        return normalize_question_text(
            f"请围绕候选人的技术栈（{kw_txt}）说明一个典型技术问题：你会如何选型、实现关键步骤并权衡取舍？"
        )

    prompt = build_tech_stack_question_prompt(
        jd=jd,
        resume_text=resume_text,
        keywords_text=kw_txt,
        index_one_based=index_one_based,
    )
    try:
        r = agent.run(prompt)
        out = (r.content or "").strip() if r else ""
        if not out:
            return normalize_question_text(
                f"请围绕候选人的技术栈（{kw_txt}）说明一个典型技术问题：你会如何选型、实现关键步骤并权衡取舍？"
            )
        return normalize_question_text(out)
    except Exception:
        return normalize_question_text(
            f"请围绕候选人的技术栈（{kw_txt}）说明一个典型技术问题：你会如何选型、实现关键步骤并权衡取舍？"
        )


def generate_project_grilling_question(
    jd: str,
    resume: str | dict[str, Any],
    history_text: str,
    *,
    project_index: int,
    within_project_turn: int,
    pressure_mode: str = "normal",
) -> tuple[str, bool]:
    """返回 (题目正文, 是否视为对上一轮同一项目线的追问)。项目首问 (within_project_turn==1) 固定为 False。"""
    mode = _normalize_pressure_mode(pressure_mode)
    agent = _get_agent(mode)
    resume_text = format_resume_for_prompt(resume)
    if agent is None:
        # 与 polish_rag_question 一致：无 Agno/Key 时不中断流程，用固定追问便于本地/Swagger 联调
        if within_project_turn <= 1:
            q = normalize_question_text(
                f"请结合简历中第 {project_index} 段重点展开的项目经历，说明你负责的核心模块、主要技术栈，以及一个难点与解决思路。"
            )
            return q, False
        q = normalize_question_text(
            "请在上一个项目话题上继续展开：当时的架构或关键实现里，你遇到的最大难点是什么，如何验证与上线？"
        )
        return q, True
    prompt = build_project_grilling_prompt(
        jd=jd,
        resume_text=resume_text,
        history_text=history_text,
        project_index=project_index,
        within_project_turn=within_project_turn,
    )
    r = agent.run(prompt)
    out = (r.content or "").strip() if r and r.content else ""
    if not out:
        return "", False
    q, follows = _parse_grilling_model_output(out)
    if not q:
        return "", False
    if within_project_turn <= 1:
        return q, False
    if follows is None:
        follows = True
    return q, follows


def opening_message(jd: str, resume: str | dict[str, Any], *, pressure_mode: str = "normal") -> str:
    mode = _normalize_pressure_mode(pressure_mode)
    agent = _get_agent(mode)
    resume_text = format_resume_for_prompt(resume)
    if agent is None:
        return (
            "你好，欢迎参加本次模拟技术面试。我已阅读你的简历材料，"
            "接下来我们先轻松交流几句，再进入技术问答环节。"
        )
    prompt = build_opening_message_prompt(jd=jd, resume_text=resume_text)
    try:
        r = agent.run(prompt)
        text = (r.content or "").strip() if r and r.content else ""
        if text and "欢迎参加本次" in text and "的面试" in text:
            return text
        if text:
            return f"欢迎参加本次模拟技术面试。{text}"
        return (
            "欢迎参加本次模拟技术面试。感谢你的参与，已了解你的简历背景，接下来我们进入正式交流。"
        )
    except Exception:
        return (
            "欢迎参加本次模拟技术面试。感谢你的参与，已了解你的简历背景，接下来我们进入正式交流。"
        )
