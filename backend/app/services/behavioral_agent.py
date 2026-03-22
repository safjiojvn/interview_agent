"""非技术面试官 Agent（Agno）：软实力题库与情景深挖。"""

from __future__ import annotations

from typing import Any

from app.services.llm_provider import LLM_NOT_CONFIGURED_HINT, try_create_deepseek_model
from app.services.resume_text import format_resume_for_prompt

_behavioral_agent: Any = None


def _get_agent() -> Any:
    global _behavioral_agent
    if _behavioral_agent is not None:
        return _behavioral_agent
    try:
        from agno.agent import Agent  # type: ignore
    except Exception:
        return None
    model = try_create_deepseek_model()
    if model is None:
        return None
    try:
        _behavioral_agent = Agent(
            name="BehavioralInterviewer",
            model=model,
            instructions=(
                "你是互联网行业的非技术面试官，考察沟通协作、学习能力、抗压与复盘等软实力。"
                "用自然、尊重的中文提问；只输出要对候选人说的内容。"
            ),
            tools=[],
        )
        return _behavioral_agent
    except Exception:
        return None


def get_behavioral_agent() -> Any:
    return _get_agent()


def polish_rag_question(
    jd: str,
    resume: str | dict[str, Any],
    base_question: str,
    *,
    index_one_based: int,
) -> str:
    agent = _get_agent()
    resume_text = format_resume_for_prompt(resume)
    if agent is None:
        return base_question.strip()
    prompt = f"""岗位描述摘要：
{jd[:2000]}

候选人简历摘要：
{resume_text[:3000]}

从软实力题库准备的第 {index_one_based} 道题（可微调表述但不要改变考察意图）：
{base_question}

请输出你要对候选人说的自然提问（中文），不要其他说明。"""
    try:
        r = agent.run(prompt)
        out = (r.content or "").strip() if r else ""
        return out or base_question.strip()
    except Exception:
        return base_question.strip()


def generate_scenario_question(
    jd: str,
    resume: str | dict[str, Any],
    history_text: str,
    *,
    round_one_based: int,
) -> str:
    agent = _get_agent()
    if agent is None:
        raise RuntimeError(f"非技术面试官 Agent 不可用。{LLM_NOT_CONFIGURED_HINT}")
    resume_text = format_resume_for_prompt(resume)
    prompt = f"""你是非技术面试官，当前是「情景与行为深挖」第 {round_one_based} 轮。

岗位描述：
{jd[:2000]}

候选人简历：
{resume_text[:4000]}

此前对话（含技术部分与软实力题库部分）摘要：
{history_text[:6000]}

请根据候选人上一轮回答，提出下一道软实力向的追问。可围绕：
背景与角色、目标与对齐、具体行动与沟通、阻力处理、结果与影响、复盘与改进等。
只输出你对候选人说的提问（中文）。"""
    r = agent.run(prompt)
    return (r.content or "").strip() if r and r.content else ""


def transition_from_technical(jd: str, resume: str | dict[str, Any]) -> str:
    agent = _get_agent()
    resume_text = format_resume_for_prompt(resume)
    if agent is None:
        return "技术部分先到这里。接下来我们聊聊协作、学习与软性能力相关的问题。"
    prompt = f"""岗位：{jd[:1200]}
简历：{resume_text[:2000]}
技术面试已结束。请用一两句中文自然过渡到「行为与软实力」面试，并引出第一道软实力题。只输出这段话。"""
    try:
        r = agent.run(prompt)
        return (r.content or "").strip() if r and r.content else "接下来我们聊聊非技术能力与团队协作相关的问题。"
    except Exception:
        return "接下来我们聊聊非技术能力与团队协作相关的问题。"
