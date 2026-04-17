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
        model = DeepSeek(id="deepseek-chat", api_key=api_key, timeout=10)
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
    depth_hint: str | None = None,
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

    depth_block = ""
    if depth_hint:
        depth_block = f"""
【本轮深挖方向提示】
{depth_hint}

请优先围绕上述深挖方向设计本轮问题草稿与 depth_plan（若需要，可以继续给出 2-3 层更深入的追问方向）。"""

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
{depth_block}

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
            # 强制兜底：确保 question_draft 不为空
            if not (plan.get("question_draft") or "").strip():
                plan["question_draft"] = _fallback_technical_question(jd=jd, resume_text=resume_text)
                plan.setdefault(
                    "reason",
                    "LLM 未返回有效问题草稿，已使用规则模板生成技术问题草稿作为兜底。",
                )
                plan.setdefault("depth_plan", [])
                plan.setdefault("target_capabilities", [])
                plan.setdefault("is_follow_up", False)
                plan.setdefault("is_final_question", False)
            return plan
    except Exception:
        pass

    # 兜底：如果 LLM 解析失败，返回一个最小 plan（且保证 question_draft 非空）
    return {
        "domain": "technical",
        "question_draft": _fallback_technical_question(jd=jd, resume_text=resume_text),
        "reason": "LLM 解析失败，使用规则模板生成技术问题草稿作为兜底。",
        "depth_plan": [],
        "target_capabilities": [],
        "is_follow_up": False,
        "is_final_question": False,
    }


def _fallback_technical_question(*, jd: str, resume_text: str) -> str:
    """
    规则兜底：在 LLM 不可用或输出不规范时，仍然给出可直接发问的技术问题草稿。
    """
    # 轻量启发式：根据 JD 关键词选一个常见技术面切题问题
    jd_lower = (jd or "").lower()
    if "分布式" in jd or "distributed" in jd_lower:
        return "请你结合一个项目，讲讲你在分布式系统里如何处理一致性、可用性与延迟之间的取舍？"
    if "并发" in jd or "concurrency" in jd_lower:
        return "请你解释一下你在项目中是如何处理并发与线程安全问题的，并举一个具体例子说明。"
    if "数据库" in jd or "mysql" in jd_lower or "sql" in jd_lower:
        return "请你讲讲一次你在数据库层面做过的性能优化：你如何定位瓶颈、做了哪些改动、效果如何？"
    if "缓存" in jd or "redis" in jd_lower:
        return "请你结合项目说明缓存的使用方式，并解释你如何处理缓存一致性与缓存击穿/雪崩问题。"
    # 默认通用技术题
    return "请你挑一个你最熟悉的项目，讲讲它的核心架构设计，以及你认为其中最关键的技术挑战是什么、你是怎么解决的？"

