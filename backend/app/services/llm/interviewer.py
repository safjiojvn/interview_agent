"""
LLM interviewer service: initialize the interviewer agent and provide
functions for greeting and answer reporting.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

from dotenv import load_dotenv

if TYPE_CHECKING:
    from agno.agent import Agent  # pragma: no cover
else:
    Agent = Any  # type: ignore[misc,assignment]


def format_resume_for_prompt(resume: str | dict[str, Any] | Any) -> str:
    if isinstance(resume, str):
        return resume

    if hasattr(resume, "model_dump"):
        resume = resume.model_dump()
    elif hasattr(resume, "dict"):
        resume = resume.dict()

    if isinstance(resume, dict):
        parts: list[str] = []
        if resume.get("name"):
            parts.append(f"姓名：{resume['name']}")
        if resume.get("contact"):
            contact = resume["contact"]
            if isinstance(contact, dict):
                if contact.get("phone"):
                    parts.append(f"电话：{contact['phone']}")
                if contact.get("email"):
                    parts.append(f"邮箱：{contact['email']}")
        if resume.get("education"):
            parts.append("\n教育经历：")
            for edu in resume["education"]:
                if isinstance(edu, dict):
                    parts.append(
                        f"  - {edu.get('school', '')} | {edu.get('major', '')} | "
                        f"{edu.get('degree', '')} | {edu.get('period', '')}"
                    )
        if resume.get("experience"):
            parts.append("\n工作/项目经历：")
            for exp in resume["experience"]:
                if isinstance(exp, dict):
                    parts.append(
                        f"  - {exp.get('company', '')} | {exp.get('position', '')} | "
                        f"{exp.get('period', '')}\n    {exp.get('description', '')}"
                    )
        if resume.get("skills"):
            parts.append(f"\n技能：{', '.join(resume['skills'])}")
        if resume.get("summary"):
            parts.append(f"\n个人简介：{resume['summary']}")

        if not parts and resume.get("raw_text"):
            return resume["raw_text"]

        return "\n".join(parts) if parts else str(resume)

    return str(resume)


_interview_agent: Agent | None = None


def _init_agent() -> Agent | None:
    global _interview_agent
    if _interview_agent is not None:
        return _interview_agent

    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        return None

    try:
        from agno.agent import Agent  # type: ignore
        from agno.models.deepseek import DeepSeek  # type: ignore
    except Exception:
        return None

    instructions = (
        "你是一个专业的互联网技术面试官。开场时请根据岗位描述与候选人简历，"
        "生成一句简短的开场表述，例如：你好，欢迎参加本次面试，请先做个自我介绍。"
        "只输出这一句开场表述，不要其他说明。"
    )
    try:
        model = DeepSeek(id="deepseek-chat", api_key=api_key)
        _interview_agent = Agent(
            name="Interviewer",
            model=model,
            instructions=instructions,
            tools=[],
        )
        return _interview_agent
    except Exception:
        return None


def get_interview_agent() -> Agent | None:
    return _init_agent()


def analyze_position_and_greet(jd: str, resume: str | dict[str, Any] | Any) -> str:
    agent = get_interview_agent()
    if agent is None:
        raise RuntimeError(
            "Agent 未初始化，无法生成开场表述。请配置 DEEPSEEK_API_KEY 并确保 Agno 可正常加载。"
        )

    resume_text = format_resume_for_prompt(resume)
    prompt = f"""请扮演技术面试官。
岗位描述：
{jd}

候选人简历：
{resume_text}

请根据以上岗位与简历，生成一句简短的开场表述，例如：你好，欢迎参加本次面试，请先做个自我介绍。只输出这一句开场表述，不要其他说明。"""
    response = agent.run(prompt)
    return (response.content or "").strip() if response.content else ""


def analyze_answer_and_report(
    user_answer: str,
    *,
    question_asked: str | None = None,
    jd: str | None = None,
    resume: str | dict[str, Any] | Any | None = None,
) -> str:
    agent = get_interview_agent()
    if agent is None:
        raise RuntimeError(
            "Agent 未初始化，无法生成分析报告。请配置 DEEPSEEK_API_KEY 并确保 Agno 可正常加载。"
        )

    parts = ["【用户回答】", user_answer]
    if question_asked:
        parts.extend(["\n【面试官所问问题】", question_asked])
    if jd:
        parts.extend(["\n【岗位描述】", jd])
    if resume:
        resume_text = format_resume_for_prompt(resume)
        parts.extend(["\n【候选人简历】", resume_text])
    context = "\n".join(parts)
    prompt = f"""你是一位互联网技术面试官兼评估专家。请根据以下面试片段信息，写一份简洁的分析报告。

{context}

请按下面结构输出一份分析报告（使用中文）：
1. 回答要点概括
2. 与岗位/问题的匹配度评价
3. 亮点与不足
4. 改进建议

只输出报告正文，不要其他开场白或结束语。"""
    response = agent.run(prompt)
    return (response.content or "").strip() if response.content else ""

