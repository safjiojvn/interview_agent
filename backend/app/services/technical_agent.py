"""技术面试官 Agent（Agno）：技术 RAG 题与项目深挖追问。"""

from __future__ import annotations

import re
from typing import Any

from app.services.llm_provider import try_create_deepseek_model
from app.services.question_sanitize import normalize_question_text
from app.services.resume_text import format_resume_for_prompt

_technical_agent: Any = None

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
        return normalize_question_text(base_question.strip())

    prompt = f"""岗位描述摘要：
{jd[:2000]}

候选人简历摘要：
{resume_text[:3000]}

从题库中为候选人准备的第 {index_one_based} 道技术题（可微调表述但不要改变考察点）：
{base_question}

请输出一句或一小段你要对候选人说的自然提问（中文），不要其他说明。
要求：单段输出，不要使用换行；不要用 1.2.3 列出多道独立大题；问号不超过 3 个。"""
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
) -> str:
    """题库不足时的兜底：基于技术栈关键词生成一题通用技术题。"""
    agent = _get_agent()
    resume_text = format_resume_for_prompt(resume)
    kw_txt = "、".join([k for k in tech_keywords if k]) if tech_keywords else ""
    if not kw_txt:
        kw_txt = "后端技术栈"

    # 无模型时仍保证流程不中断：给一个确定性的通用题干。
    if agent is None:
        return normalize_question_text(
            f"请围绕候选人的技术栈（{kw_txt}）说明一个典型技术问题：你会如何选型、实现关键步骤并权衡取舍？"
        )

    prompt = f"""岗位描述摘要：
{jd[:2000]}

候选人简历摘要：
{resume_text[:3000]}

候选人技术栈关键词：
{kw_txt}

当前为技术题第 {index_one_based} 道（用于题库抽取不足时的兜底题）：请输出一句或一小段你要对候选人说的自然提问（中文）。
请保持考察点为“核心机制 + 实现步骤 + 关键权衡/取舍”，不要输出任何说明或分析。

严格要求：
- 不要以「你好/您好」或候选人姓名开头；
- 单段输出，不要使用换行符；
- 不要用 1.2.3 列多道独立大题；
- 问号不超过 3 个。
"""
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
    round_one_based: int,
) -> tuple[str, bool]:
    """返回 (题目正文, 是否视为对上一轮同一项目线的追问)。首轮固定为 False。"""
    agent = _get_agent()
    resume_text = format_resume_for_prompt(resume)
    if agent is None:
        # 与 polish_rag_question 一致：无 Agno/Key 时不中断流程，用固定追问便于本地/Swagger 联调
        q = normalize_question_text(
            f"请结合简历中另一段或尚未充分展开的项目经历（第 {round_one_based} 轮）："
            "说明你负责的核心模块、主要技术栈，以及一个难点与解决思路。"
        )
        # 联调文案偏向「换一段经历」，视为新开项目段首问
        return q, False
    prompt = f"""你是技术面试官，当前是「项目深挖」第 {round_one_based} 轮。

岗位描述：
{jd[:2000]}

候选人简历：
{resume_text[:4000]}

此前对话摘要（含技术题库与项目追问）：
{history_text[:6000]}

请根据候选人上一轮的回答，提出下一道技术向题目。严格要求：
- 只输出一道题，整段为连续中文，题目正文不要使用换行符，不要用 1.2.3. 编号列出多道独立问题；
- 全句问号不超过 3 个；若需并列要点，用顿号连接，不要拆成多段提问；
- 考察节奏：通常可围绕同一段项目经历连续追问约 2～3 轮，把架构、难点、取舍问透；当该段已问得差不多、或上一答已充分展开时，再自然切换到简历中另一段项目（仅一段项目经历则全程围绕该段深入，不要虚构项目）；
- 换项目要自然衔接，不要机械按轮次切换；可顺着对方刚提到的点继续深挖，但避免重复已充分回答过的同一子问题；
- 输出格式（必须严格遵守）：第 1 行且仅含机器标记——若本题是「新开一段项目经历」的第一问（含刚换到另一段经历），输出 FOLLOWUP:0；若本题是在上一轮同一项目/同一话题上的追问，输出 FOLLOWUP:1。第 2 行起只写要对候选人说的题目正文（单段、无换行）。"""
    r = agent.run(prompt)
    out = (r.content or "").strip() if r and r.content else ""
    if not out:
        return "", False
    q, follows = _parse_grilling_model_output(out)
    if not q:
        return "", False
    if round_one_based <= 1:
        return q, False
    if follows is None:
        follows = True
    return q, follows


def opening_message(jd: str, resume: str | dict[str, Any]) -> str:
    agent = _get_agent()
    resume_text = format_resume_for_prompt(resume)
    if agent is None:
        return (
            "你好，欢迎参加本次模拟技术面试。我已阅读你的简历材料，"
            "接下来我们先轻松交流几句，再进入技术问答环节。"
        )
    prompt = f"""岗位：{jd[:1200]}
简历摘要：{resume_text[:2000]}

请只写技术面试的「开场白」（2～4 句，口语化中文）：
- 必须包含完整欢迎句式：文中要出现「欢迎参加本次」与「的面试」两处文字，中间嵌入简短称谓（如「模拟技术」「后端开发工程师岗位」等，从岗位概括，约 4～12 字）；
- 可简要肯定对方背景与岗位匹配度，并说明接下来将进入交流/技术环节；
- 不要提出任何具体技术问题；不要出现「先聊聊」「请谈谈」「能否说说」等实质提问；
- 不要要求候选人做自我介绍（自我介绍会由系统单独作为下一句话给出）。

只输出开场话术本身。"""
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
