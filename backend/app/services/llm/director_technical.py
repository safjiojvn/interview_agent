"""
Director Agent1（技术面试官/技术策略）：

- 分析用户输入的所有信息，从专业知识/技能角度考察（可包含“写代码/实现方案/原理”类）
- 结合简历选择 2-3 个技术考察维度并制定提问路线图
- 为“动态追问/深挖”设计策略：例如对某一题进行 3-5 层下钻追问（不输出最终题目原文）
- 对技术考察提供“知识增强”入口：Router RAG（算法/网络/OS/官方文档/工程实践等），当前以 Mock 预留
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

from dotenv import load_dotenv

from app.services.llm.interviewer import format_resume_for_prompt
import json

if TYPE_CHECKING:
    from agno.agent import Agent  # pragma: no cover
else:
    Agent = Any  # type: ignore[misc,assignment]


_director_tech_agent: Agent | None = None


def _init_director_tech_agent() -> Agent | None:
    global _director_tech_agent
    if _director_tech_agent is not None:
        return _director_tech_agent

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
        "你是 Director Agent1（技术面试官/技术策略）。"
        "你不直接给出最终题目原文，而是为 Interviewer Agent 制定“下一题如何问”的技术策略："
        "1）从岗位与简历中抽取 2-3 个关键技术维度（例如：语言核心、算法、系统设计、网络与并发、工程实践与工具链）；"
        "2）判断是否应该围绕上一题深挖，若深挖，请给出 3-5 层追问的方向链路（每层说明验证点）；"
        "3）若切换主题，请指出更合适的切入点（简历项目/技术栈）与期望验证能力；"
        "4）可给出“写代码/实现方案/复杂度/边界条件/可观测性/故障注入”等深度建议。"
        "输出中文策略建议，条理清晰，避免写出完整题目原文。"
    )
    try:
        model = DeepSeek(id="deepseek-chat", api_key=api_key)
        _director_tech_agent = Agent(
            name="DirectorAgent1_Technical",
            model=model,
            instructions=instructions,
            tools=[],
        )
        return _director_tech_agent
    except Exception:
        return None


def get_director_tech_agent() -> Agent | None:
    return _init_director_tech_agent()


def router_rag_tech_context(*, jd: str, resume_text: str, history_text: str) -> str:
    """
    Router RAG（技术）Mock：未来可根据当前主题路由到不同知识库/检索源。

    预留输出：一小段“可用于增强专业性”的提示片段（算法/网络/OS/官方文档/工程实践等）。
    当前不做真实检索，返回空或固定模板即可。
    """
    # TODO: 接入真正的向量检索/知识库后在此返回检索到的要点
    return ""


def _parse_json_from_response(content: str) -> dict[str, Any]:
    raw = (content or "").strip()
    if raw.startswith("```json"):
        raw = raw[7:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    raw = raw.strip()
    if not raw:
        return {}
    return json.loads(raw)


def suggest_technical_direction(
    *,
    jd: str,
    resume: str | dict[str, Any],
    history_text: str,
    current_count: int,
    remaining: int,
) -> dict[str, Any]:
    """返回技术向 question_plan（包含问题草稿与出题理由等）。

    返回字段示例：
    {
      "domain": "technical",
      "question_draft": "...",
      "reason": "...",
      "depth_plan": ["第1层追问方向...", "..."],
      "target_capabilities": ["system_design", "network_concurrency"],
      "is_follow_up": true,
      "is_final_question": false
    }
    """
    agent = get_director_tech_agent()
    if agent is None:
        return {}

    resume_text = format_resume_for_prompt(resume)
    rag_hint = router_rag_tech_context(jd=jd, resume_text=resume_text, history_text=history_text)

    prompt = f"""你是 Director Agent1（技术面试官/技术策略），负责为下一题生成【技术向提问计划】。

【岗位描述】
{jd}

【候选人简历】
{resume_text}

【已发生的问答（按时间顺序）】
{history_text}

【进度信息】
当前已提问题数：{current_count}，剩余题数上限约：{remaining}。

【技术知识增强（Router RAG，可能为空）】
{rag_hint or "（暂无检索到的增强要点，可忽略。）"}

请你输出一个 JSON 对象，严格遵循以下格式（字段不能省略，可以用空字符串或空数组）：
{{
  "domain": "technical",
  "question_draft": "给候选人的问题草稿（技术向，可以是自然语言，将来会再做语言润色）",
  "reason": "出这道题的理由，后续用于评估报告和候选人复盘",
  "depth_plan": [
    "深挖第1层：追问方向 + 要验证的技术点",
    "深挖第2层：...",
    "深挖第3层：..."
  ],
  "target_capabilities": [
    "language_core",
    "system_design"
  ],
  "is_follow_up": true,
  "is_final_question": false
}}

要求：
- 只输出 JSON，不要任何解释文字；
- question_draft 必须是一个可以直接对候选人发问的问题句子；不要写“请出一道题”之类的元指令。"""

    try:
        response = agent.run(prompt)
        plan = _parse_json_from_response(response.content or "")
        if isinstance(plan, dict):
            plan.setdefault("domain", "technical")
            return plan
    except Exception:
        pass

    # 兜底：如果 LLM 解析失败，返回一个最小 plan
    return {
        "domain": "technical",
        "question_draft": "",
        "reason": "",
        "depth_plan": [],
        "target_capabilities": [],
        "is_follow_up": False,
        "is_final_question": False,
    }

