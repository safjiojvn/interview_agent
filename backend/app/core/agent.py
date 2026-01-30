"""
Agno Agent 初始化与「分析岗位并提问」核心逻辑。
"""
from __future__ import annotations#启用延迟类型注解，允许在类型提示中引用尚未定义的类

import json
import os
from typing import Any

from agno.agent import Agent
from agno.models.deepseek import DeepSeek
from dotenv import load_dotenv


def _format_resume_for_prompt(resume: str | dict[str, Any] | Any) -> str:
    """
    将简历（字符串或结构化 JSON）格式化为提示词中的文本。
    
    Args:
        resume: 简历内容，可以是：
            - 字符串：直接使用
            - 字典：结构化的简历 JSON
            - Pydantic 模型：转换为字典后格式化
            
    Returns:
        格式化的简历文本
    """
    if isinstance(resume, str):
        return resume
    
    # 如果是 Pydantic 模型，转换为字典
    if hasattr(resume, 'model_dump'):
        resume = resume.model_dump()
    elif hasattr(resume, 'dict'):
        resume = resume.dict()
    
    if isinstance(resume, dict):
        # 格式化结构化简历
        parts = []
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
        
        # 如果没有提取到结构化信息，使用原始文本
        if not parts and resume.get("raw_text"):
            return resume["raw_text"]
        
        return "\n".join(parts) if parts else str(resume)
    
    return str(resume)

# 网页搜索工具（可选）
try:
    from agno.tools.duckduckgo import DuckDuckGoTools
    from ddgs.exceptions import DDGSException
    _SEARCH_AVAILABLE = True
except ImportError:#如果导入失败（库未安装），将相关类设为None并标记为不可用
    DuckDuckGoTools = None  # type: ignore[misc, assignment]
    DDGSException = None  # type: ignore[misc, assignment]
    _SEARCH_AVAILABLE = False

if _SEARCH_AVAILABLE:#如果网页搜索可用，定义一个提示文案，当搜索失败时返回
    _SEARCH_FALLBACK_MSG = "（网页搜索暂无结果，请仅根据已提供的岗位描述与候选人简历生成开场问题，不要重复调用搜索。）"

    class _WebSearchWithFallback(DuckDuckGoTools):
        """搜索失败时返回说明文案，避免 Agent 报错中断。"""

        def web_search(self, query: str, max_results: int = 5) -> str:
            try:
                return super().web_search(query=query, max_results=max_results)
            except DDGSException:
                return _SEARCH_FALLBACK_MSG


# 模块级变量，用于存储Agent单例实例
_interview_agent: Agent | None = None


def _init_agent() -> Agent | None:
    """加载环境变量并初始化 Agno Agent。"""
    global _interview_agent
    if _interview_agent is not None:
        return _interview_agent
    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        return None
	#根据搜索工具可用性配置工具列表,可用时创建搜索工具实例，否则为空列表
    _tools = (
        [_WebSearchWithFallback(enable_search=True, enable_news=False)]
        if _SEARCH_AVAILABLE
        else []
    )
    _instr = (
        "你是一个专业的互联网技术面试官。你拥有 web_search 工具，可在需要时先搜索网络，再结合岗位描述与候选人简历作答。"
        "请根据用户的简历和岗位描述，必要时先搜索补充信息，再生成一个开场问题。只输出这一道问题，不要其他说明。"
        if _SEARCH_AVAILABLE
        else "你是一个专业的互联网技术面试官。请根据用户的简历和岗位描述，生成一个开场问题。只输出这一道问题，不要其他说明。"
    )
    try:
        model = DeepSeek(id="deepseek-chat", api_key=api_key)
        _interview_agent = Agent(
            name="Interviewer",
            model=model,
            instructions=_instr,
            tools=_tools,
        )
        return _interview_agent
    except Exception:
        return None


def get_interview_agent() -> Agent | None:
    """返回已初始化的面试 Agent，未初始化时尝试初始化。"""
    return _init_agent()


def analyze_position_and_greet(jd: str, resume: str | dict[str, Any] | Any) -> str:
    """
    分析岗位描述和简历，设计并返回开场提问。
    
    Args:
        jd: 岗位描述
        resume: 简历内容，可以是字符串或结构化 JSON（字典或 Pydantic 模型）
    """
    agent = get_interview_agent()
    if agent is None:
        raise RuntimeError(
            "Agent 未初始化，无法生成问题。请配置 DEEPSEEK_API_KEY 并确保 Agno 可正常加载。"
        )
    
    # 格式化简历
    resume_text = _format_resume_for_prompt(resume)
    
    prompt = f"""请扮演技术面试官。
岗位描述：
{jd}

候选人简历：
{resume_text}

请根据以上岗位与简历，生成一个开场问题，用于了解候选人与该岗位的匹配度。只输出这一道问题，不要其他说明。"""
    response = agent.run(prompt)
    return (response.content or "").strip() if response.content else ""


def analyze_answer_and_report(
    user_answer: str,
    *,
    question_asked: str | None = None,
    emotion_label: str | None = None,
    emotion_confidence: float | None = None,
    jd: str | None = None,
    resume: str | dict[str, Any] | Any | None = None,
) -> str:
    """
    分析用户回答及情感识别结果，给出分析报告。
    结合用户回答内容，可选的情感标签/置信度、原问题、JD、简历，生成结构化分析报告。
    """
    agent = get_interview_agent()
    if agent is None:
        raise RuntimeError(
            "Agent 未初始化，无法生成分析报告。请配置 DEEPSEEK_API_KEY 并确保 Agno 可正常加载。"
        )
    parts = ["【用户回答】", user_answer]
    if question_asked:
        parts.extend(["\n【面试官所问问题】", question_asked])
    if emotion_label is not None or emotion_confidence is not None:
        emo = f"情感标签: {emotion_label or '未提供'}"
        if emotion_confidence is not None:
            emo += f", 置信度: {emotion_confidence:.2f}"
        parts.extend(["\n【情感识别结果】", emo])
    if jd:
        parts.extend(["\n【岗位描述】", jd])
    if resume:
        resume_text = _format_resume_for_prompt(resume)
        parts.extend(["\n【候选人简历】", resume_text])
    context = "\n".join(parts)
    prompt = f"""你是一位互联网技术面试官兼评估专家。请根据以下面试片段信息，写一份简洁的分析报告。

{context}

请按下面结构输出一份分析报告（使用中文）：
1. 回答要点概括
2. 与岗位/问题的匹配度评价
3. 亮点与不足
4. 情感表现简评（若提供了情感识别结果则简要评述，否则可略过）
5. 改进建议

只输出报告正文，不要其他开场白或结束语。"""
    response = agent.run(prompt)
    return (response.content or "").strip() if response.content else ""
