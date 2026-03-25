"""非技术面试官 Agent（Agno）：软实力题库与情景深挖。"""

from __future__ import annotations

from typing import Any

from app.services.llm_provider import LLM_NOT_CONFIGURED_HINT, try_create_deepseek_model
from app.services.question_sanitize import normalize_question_text, strip_leading_greeting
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
        return normalize_question_text(base_question.strip())
    prompt = f"""岗位描述摘要：
{jd[:2000]}

候选人简历摘要：
{resume_text[:3000]}

从软实力题库准备的第 {index_one_based} 道题（可微调表述但不要改变考察意图）：
{base_question}

请输出你要对候选人说的自然提问（中文），不要其他说明。
要求：面试对话已在进行，不要用「你好」「您好」或直呼姓名开头，不要重复寒暄；单段输出，不要使用换行符；问号不超过 3 个。"""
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

重要约束（用于去重）：系统会在上一段先给出“技术→非技术”的交接语并拼接到本题前面；
因此本题不要再复述/回指技术细节、项目经验、刚才我们聊了什么（例如不要以「刚才/此前/我们聊了你的项目经验/技术细节很扎实」之类开头）。
请直接从软实力问题本体开始提问（“我想了解你在……方面的经历/你遇到过……吗”等）。

严格要求：不要用「你好」「您好」或直呼姓名开头；单段连续输出，不要使用换行符；只提一道题，问号不超过 3 个，不要用编号列出多道独立问题。
只输出你对候选人说的提问（中文）。"""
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


def transition_from_technical(jd: str, resume: str | dict[str, Any]) -> str:
    agent = _get_agent()
    resume_text = format_resume_for_prompt(resume)
    if agent is None:
        return normalize_question_text(
            "技术部分先到这里。接下来由我从协作、沟通与学习等角度继续和你聊几句。"
        )
    prompt = f"""岗位：{jd[:1200]}
简历：{resume_text[:2000]}

技术问答环节已结束。请只写 1～2 句「交接语」：自然过渡到行为与软实力考察，语气轻松、专业。
严格要求：
- 不要使用「你好」「您好」或候选人姓名；
- 不要提出任何问题（不要出现「假设」「如果」「请」「能否」「聊聊」引导的具体情景或题目）；
- 不要预告或代替下一道题的内容（下一道题由系统单独给出）；
- 可提及接下来会关注沟通、协作、抗压、学习等非技术维度。

只输出交接语本身，不要使用换行。"""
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
