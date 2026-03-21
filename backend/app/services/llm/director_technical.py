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
import requests
import os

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
        "你是 Director Agent1（技术面试官/技术提问策略制定者）。"
        "你的目标是：结合岗位 JD、候选人简历和刚刚的问答，从中抓住有价值的技术线索，"
        "设计“下一题要问什么”和“如果对方答得泛/虚/模糊，应该顺着哪些点继续追问”。"
        "你不负责和候选人直接对话，只负责："
        "1）选出本轮要围绕的技术抓手（来自简历或刚刚的回答，例如某个项目、模块、技术栈、优化点等）；"
        "2）围绕这个抓手给出一条可以直接发问的技术问题草稿 question_draft；"
        "3）设计 2-4 条自然的人味追问链路 depth_plan，每一条都建立在候选人可能说过的话或简历内容之上，"
        "顺着 TA 自己给出的线索往下挖真实细节，而不是生硬换话题。"
        "不强制你每次都去问复杂度/边界/观测性等固定工程套路，优先围绕简历上的点和刚刚的回答线索深挖。"
        "你必须严格遵守我们约定的 JSON 结构，只输出 JSON，不输出任何解释或前后缀。"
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
    # Respect USE_RAG toggle (allow disabling RAG in dev/CI)
    use_rag = os.getenv("USE_RAG", "true").lower()
    if use_rag not in {"1", "true", "yes"}:
        return ""

    # 优先尝试调用本地 RAG 服务（如果已部署）来获取增强上下文
    try:
        rag_url = os.getenv("RAG_SERVICE_URL", "http://127.0.0.1:8000/rag")
        # 组装查询：简短描述 JD + 简历 + 历史，作为检索 query
        query = f"JD: {jd}\n\nResume: {resume_text}\n\nHistory:\n{history_text}"
        resp = requests.post(rag_url, json={"query": query, "top_k": 5}, timeout=3.0)
        if resp.status_code == 200:
            body = resp.json()
            # 期望 body 包含 retrieved 列表，每项包含 text/source
            retrieved = body.get("retrieved") or []
            pieces = []
            for r in retrieved:
                t = r.get("text") or ""
                src = r.get("source") or r.get("id") or ""
                if t:
                    pieces.append(f"Source: {src}\n{t}")
            return "\n\n".join(pieces) if pieces else ""
    except Exception:
        # 忽略错误并回退到空字符串（Director 会处理空的 rag_hint）
        pass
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

    prompt = f"""你现在要为“下一题”生成【技术向提问计划 question_plan】。

【岗位描述 JD】
{jd}

【候选人简历（已格式化）】
{resume_text}

【已发生的问答（按时间顺序，可能已压缩）】
{history_text}

【当前进度】
当前已经提问数量：{current_count}，
预计本场最多题数：{current_count + remaining}，
剩余可用题数（含本题）：{remaining}。

【技术知识增强（Router RAG，可能为空）】
{rag_hint or "（暂无检索到的增强要点，可忽略。）"}
{depth_block}

请你从“简历 + 上述历史问答”中，挑选一个最值得继续聊的技术抓手（例如：某个项目、某个模块、某次优化、某个技术栈、他自己强调的困难/亮点），围绕它设计：

1. 一句可以直接对候选人说出来的技术问题草稿 question_draft，要自然、口语化，像真实面试官会说的话。
2. 2–4 条基于“候选人可能会怎么回答”而设计的追问方向 depth_plan，每一条都顺着他的说法往下挖，而不是生硬换话题。
   优先追问他自己提到的：负责/主导的部分、遇到的困难或取舍、用过的技术和方案、以及他认为的亮点或结果。

请严格输出一个 JSON 对象，必须遵循以下结构（字段不能省略，可以用空字符串或空数组）：
{{
  "domain": "technical",
  "question_draft": "给候选人的技术问题草稿，可以直接发问。",
  "reason": "为什么出这道技术题，这一题想验证什么能力。",
  "depth_plan": [
    "第1层追问：顺着候选人刚刚提到的某个点，让 TA 把当时的背景和自己负责的那一块说清楚。",
    "第2层追问：让 TA 具体讲讲自己是怎么做的、做了哪些关键决策、和谁协作。",
    "第3层追问：围绕 TA 提到的困难/风险/权衡继续问，当时是怎么想的、有没有别的方案、最后怎么落地。",
    "第4层追问（可选）：如果 TA 提到踩坑/后悔/改进，就让 TA 展开这部分的反思。"
  ],
  "target_capabilities": [
    "language_core",
    "algorithm_and_data_structure",
    "system_design",
    "network_and_concurrency",
    "engineering_practice"
  ],
  "is_follow_up": true,
  "is_final_question": false
}}

要求：
- 只输出 JSON，不要任何解释、总结或前后缀；
- question_draft 必须是一句可以直接说给候选人的问题，而不是“请出一道关于 XX 的题”这种元指令；
- depth_plan 每一条都要说明“准备顺着候选人哪类说法继续挖、想看出什么”，避免模板化的“请详细说说”； 
- target_capabilities 从给定标签中选出 1–3 个最相关的即可。"""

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

