"""
LLM interviewer service：对话 Agent。

职责：
- 根据岗位描述与简历生成自然的开场问候（create-session 首题）
- 根据 Director 给出的 question_plan，用自然、流畅的中文对候选人发问
- 在需要时生成针对单题回答的分析报告
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

from dotenv import load_dotenv

if TYPE_CHECKING:
    from agno.agent import Agent  # pragma: no cover
else:
    Agent = Any  # type: ignore[misc,assignment]

#将不同格式的简历数据统一转换为适合输入到大语言模型(LLM)提示词的文本格式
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
        raise RuntimeError(
            "未配置 DEEPSEEK_API_KEY。请在项目根目录创建 .env 文件并填写：DEEPSEEK_API_KEY=你的key（获取：https://platform.deepseek.com/api_keys）"
        )

    try:
        from agno.agent import Agent  # type: ignore
        from agno.models.deepseek import DeepSeek  # type: ignore
    except Exception as e:
        raise RuntimeError(f"Agno/DeepSeek 加载失败: {e}") from e

    instructions = (
        "你是一名互联网行业模拟面试的对话 Agent，负责用自然、专业的中文与候选人交流。"
        "你会收到不同的任务说明，例如：生成开场问候、根据给定的问题草稿用更自然的方式向候选人提问等。"
        "始终：1）用中文回答；2）严格遵守任务描述中的格式与输出要求；3）不要添加多余的解释说明。"
    )
    base_url = os.getenv("DEEPSEEK_BASE_URL", "").strip() or None
    try:
        model_kw = {"id": "deepseek-chat", "api_key": api_key}
        if base_url:
            model_kw["base_url"] = base_url
        model = DeepSeek(**model_kw)
        _interview_agent = Agent(
            name="Interviewer",
            model=model,
            instructions=instructions,
            tools=[],
        )
        return _interview_agent
    except Exception as e:
        raise RuntimeError(
            f"DeepSeek Agent 初始化失败（请检查 DEEPSEEK_API_KEY 是否有效、网络是否可访问 api.deepseek.com）: {e}"
        ) from e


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


def render_question_from_draft(draft_question: str, pressure_mode: str | None = None) -> str:
    """
    将 Director 给出的“问题草稿”渲染为更自然的问话。

    约定：
    - 输入的 `draft_question` 已经是可直接对候选人发问的句子（Director 负责产出）
    - 本函数仅做轻量语言润色（不改变考察意图/不引入新主题）
    """
    draft_question = (draft_question or "").strip()
    if not draft_question:
        return ""

    # 压力模式：gentle / normal / stress，可由前端设置并透传进来
    mode = (pressure_mode or "normal").lower().strip()
    if mode not in {"gentle", "normal", "stress"}:
        mode = "normal"

    agent = get_interview_agent()
    if agent is None:
        # 无 LLM 能力时，保底仍返回草稿，但这属于降级路径
        return draft_question

    if mode == "gentle":
        tone_block = """你处于【温柔模式】：
- 整体语气温和、鼓励，多用肯定性的开场（例如“刚才那部分你讲得很好，我们再聊聊……”）；
- 避免过于尖锐或给人压力的措辞。"""
    elif mode == "stress":
        tone_block = """你处于【压力模式】：
- 语气保持专业和克制，但可以更直接、更追问本质；
- 可以点出候选人回答里可能不清晰或可怀疑的地方，引导对方进一步说明；
- 避免人身攻击或情绪化措辞。"""
    else:  # normal
        tone_block = """你处于【正常模式】：
- 语气介于温和与压力之间，既保持专业友好，又不过分铺垫；
- 直接而清晰地提出问题即可。"""

    prompt = f"""你是一位互联网行业面试官。下面给你一条“问题草稿”，请在不改变考察意图的前提下，用指定压力模式的语气重新组织成更自然的提问。

{tone_block}

【问题草稿】
{draft_question}

要求：
1. 不要改变问题的考察意图，不要引入新的无关信息；
2. 可以根据当前模式增加一些的过渡语，但不要太过冗长铺垫；
3. 只输出你要对候选人说的那一句或一小段话，不要任何解释说明。"""

    response = agent.run(prompt)
    return (response.content or "").strip() if response.content else draft_question

