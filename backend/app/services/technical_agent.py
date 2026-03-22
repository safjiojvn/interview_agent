"""技术面试官 Agent（Agno）：技术 RAG 题与项目深挖追问。"""

from __future__ import annotations

from typing import Any

from app.services.llm_provider import LLM_NOT_CONFIGURED_HINT, try_create_deepseek_model
from app.services.resume_text import format_resume_for_prompt

_technical_agent: Any = None


def _get_agent() -> Any:
    global _technical_agent
    if _technical_agent is not None:
        return _technical_agent
    try:
        from agno.agent import Agent  # type: ignore
    except Exception:
        return None
    model = try_create_deepseek_model()
    if model is None:
        return None
    try:
        _technical_agent = Agent(
            name="TechnicalInterviewer",
            model=model,
            instructions=(
                "你是互联网行业的技术面试官，考察候选人的技术硬实力。"
                "用专业、自然的中文提问；只输出要对候选人说的提问内容，不要旁白或解析。"
            ),
            tools=[],
        )
        return _technical_agent
    except Exception:
        return None


def get_technical_agent() -> Any:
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

从题库中为候选人准备的第 {index_one_based} 道技术题（可微调表述但不要改变考察点）：
{base_question}

请输出一句或一小段你要对候选人说的自然提问（中文），不要其他说明。"""
    try:
        r = agent.run(prompt)
        out = (r.content or "").strip() if r else ""
        return out or base_question.strip()
    except Exception:
        return base_question.strip()


def generate_project_grilling_question(
    jd: str,
    resume: str | dict[str, Any],
    history_text: str,
    *,
    round_one_based: int,
) -> str:
    agent = _get_agent()
    if agent is None:
        raise RuntimeError(f"技术面试官 Agent 不可用。{LLM_NOT_CONFIGURED_HINT}")
    resume_text = format_resume_for_prompt(resume)
    prompt = f"""你是技术面试官，当前是「项目深挖」第 {round_one_based} 轮。

岗位描述：
{jd[:2000]}

候选人简历：
{resume_text[:4000]}

此前对话摘要（含技术题库与项目追问）：
{history_text[:6000]}

请根据候选人上一轮的回答，提出下一道技术向的追问。要求：
- 围绕简历中的具体项目/技术点，可追问：实现细节、你负责的部分、难点与取舍、技术选型、协作、结果与指标等；
- 可顺着对方刚提到的点继续深挖；
- 只输出你对候选人说的提问（中文），不要解释你的出题意图。"""
    r = agent.run(prompt)
    return (r.content or "").strip() if r and r.content else ""


def opening_message(jd: str, resume: str | dict[str, Any]) -> str:
    agent = _get_agent()
    resume_text = format_resume_for_prompt(resume)
    if agent is None:
        return "你好，欢迎参加本次模拟面试。我们先从技术问题开始。"
    prompt = f"""岗位：{jd[:1200]}
简历摘要：{resume_text[:2000]}
请用一两句中文做技术面试开场，并自然过渡到接下来第一道技术题。只输出开场话术。"""
    try:
        r = agent.run(prompt)
        return (r.content or "").strip() if r and r.content else "你好，欢迎参加本次模拟面试。"
    except Exception:
        return "你好，欢迎参加本次模拟面试。"
