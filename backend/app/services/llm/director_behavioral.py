"""
Director Agent2（非技术面试官/行为面策略）：

根据图中要求，负责：
- 分析用户输入的所有信息，围绕“项目/团队协作/抗压/学习能力”等行为面维度提问
- 使用/参考 STAR 等行为面试方法论，形成动态追问与深挖策略（不输出最终题目原文）
- 可接入 RAG：大厂领导力准则、胜任力模型、心理学/HR 相关资料等（当前 Mock 预留）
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


_director_behavior_agent: Agent | None = None


def _init_director_behavior_agent() -> Agent | None:
    global _director_behavior_agent
    if _director_behavior_agent is not None:
        return _director_behavior_agent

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
        "你是 Director Agent2（非技术面试官/行为面与软技能提问策略制定者）。"
        "你的目标是：抓住候选人在简历或刚刚回答中提到的具体故事或情境，"
        "让 TA 把这个故事讲得更完整、更真实，包括 TA 怎么想、怎么做、带来什么影响、事后如何反思。"
        "你不直接跟候选人对话，只负责："
        "1）从简历和历史问答中选出一个最值得继续聊的故事/情境（高压项目、团队冲突、跨组协作、快速学习、失败与挫折等）；"
        "2）围绕这个故事写出一句可以直接发问的行为面问题草稿 question_draft；"
        "3）按照 STAR（Situation/Task/Action/Result）为这个故事设计 4 条具体的追问指引 star_plan，"
        "每一条都贴着这个故事本身来写，而不是模板化语言。"
        "你必须严格遵守约定好的 JSON 结构，只输出 JSON，不输出任何解释或前后缀。"
    )
    try:
        model = DeepSeek(id="deepseek-chat", api_key=api_key)
        _director_behavior_agent = Agent(
            name="DirectorAgent2_Behavioral",
            model=model,
            instructions=instructions,
            tools=[],
        )
        return _director_behavior_agent
    except Exception:
        return None


def get_director_behavior_agent() -> Agent | None:
    return _init_director_behavior_agent()


def rag_behavior_context(*, jd: str, resume_text: str, history_text: str) -> str:
    """
    行为面 RAG Mock：未来可检索大厂领导力准则、胜任力模型、心理学/HR 资料等。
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


def suggest_behavioral_direction(
    *,
    jd: str,
    resume: str | dict[str, Any],
    history_text: str,
    current_count: int,
    remaining: int,
    star_hint: str | None = None,
) -> dict[str, Any]:
    """返回非技术/行为面的 question_plan。"""
    agent = get_director_behavior_agent()
    if agent is None:
        return {}

    resume_text = format_resume_for_prompt(resume)
    rag_hint = rag_behavior_context(jd=jd, resume_text=resume_text, history_text=history_text)

    star_block = ""
    if star_hint:
        star_block = f"""
【本轮 STAR 深挖方向提示】
{star_hint}

请优先围绕上述 STAR 维度设计本轮问题草稿与 star_plan（若需要，可以继续给出 2-3 层更深入的追问方向）。"""

    prompt = f"""你现在要为“下一题”生成【行为面/软技能提问计划 question_plan】。

【岗位描述 JD】
{jd}

【候选人简历】
{resume_text}

【已发生的问答】
{history_text}

【当前进度】
当前已经提问数量：{current_count}，
预计本场最多题数：{current_count + remaining}，
剩余可用题数（含本题）：{remaining}。

【行为面知识增强（RAG，可能为空）】
{rag_hint or "（暂无检索到的增强要点，可忽略。）"}
{star_block}

请你：
1. 从“简历 + 历史问答”中，挑选一个最值得继续聊的故事/情境（例如：高压项目、团队冲突、跨组协作、从零学习一门新技术、失败或挫折经历等）； 
2. 围绕这个故事，写出一句自然的行为面问题 question_draft，让候选人先把故事讲清楚； 
3. 为这个故事设计一份 STAR 式追问计划 star_plan，包含 4 条，分别对应 S/T/A/R，每条都写成“如何顺着他的话继续问”的指引。

请严格输出一个 JSON 对象，必须遵循以下结构（字段不能省略，可以用空字符串或空数组）：
{{
  "domain": "non_technical",
  "question_draft": "给候选人的行为面/软技能问题草稿，可以直接发问。",
  "reason": "为什么出这道行为面题，这一题想观察/验证什么能力。",
  "star_plan": [
    "S：顺着候选人刚刚提到的这个故事，让 TA 把当时的背景、团队、目标和自己所处的位置说清楚。",
    "T：追问 TA 需要对哪些结果负责，这些目标是怎么被确认和对齐的。",
    "A：重点追问 TA 具体做了什么、如何推进、怎么和别人沟通、遇到阻力时怎么处理。",
    "R：追问结果和影响（数据/事实/反馈），以及 TA 自己的复盘：哪里做得好、哪里可以改进、如果重来会怎么做。"
  ],
  "target_capabilities": [
    "self_awareness",
    "learning_ability",
    "teamwork",
    "communication",
    "stress_resistance",
    "ownership"
  ],
  "is_follow_up": true,
  "is_final_question": false
}}

要求：
- 只输出 JSON，不要任何解释、说明或前后缀；
- question_draft 要像真实面试官会说的话，把故事的大致主题点出来（例如“在你刚才提到的那个 XXX 项目里……”）； 
- star_plan 的 4 条要尽量具体，指明要顺着候选人哪些可能的说法继续追问，避免空泛模板化语言；
- target_capabilities 从给定标签中选出 1–3 个最主要的能力维度即可。"""

    try:
        response = agent.run(prompt)
        plan = _parse_json_from_response(response.content or "")
        if isinstance(plan, dict):
            plan.setdefault("domain", "non_technical")
            if not (plan.get("question_draft") or "").strip():
                plan["question_draft"] = _fallback_behavioral_question(jd=jd)
                plan.setdefault(
                    "reason",
                    "LLM 未返回有效问题草稿，已使用规则模板生成行为面问题草稿作为兜底。",
                )
                plan.setdefault("star_plan", [])
                plan.setdefault("target_capabilities", [])
                plan.setdefault("is_follow_up", False)
                plan.setdefault("is_final_question", False)
            return plan
    except Exception:
        pass

    return {
        "domain": "non_technical",
        "question_draft": _fallback_behavioral_question(jd=jd),
        "reason": "LLM 解析失败，使用规则模板生成行为面问题草稿作为兜底。",
        "star_plan": [],
        "target_capabilities": [],
        "is_follow_up": False,
        "is_final_question": False,
    }


def _fallback_behavioral_question(*, jd: str) -> str:
    """
    规则兜底：在 LLM 不可用或输出不规范时，仍然给出可直接发问的行为面问题草稿。
    """
    # 根据 JD 关键词选择更贴近岗位的软技能方向
    if "协作" in jd or "团队" in jd:
        return "请你分享一次团队协作中出现分歧或冲突的经历，你当时的目标是什么、做了哪些行动、最终结果和复盘是什么？"
    if "抗压" in jd or "压力" in jd:
        return "请你分享一次你在高压力或紧急截止期下推进工作的经历，你如何安排优先级、如何沟通协调、结果如何？"
    if "学习" in jd or "成长" in jd:
        return "请你举例说明你最近一次快速学习并落地新技术/新领域的经历，你是如何学习、如何验证效果的？"
    return "请你分享一次你负责的项目经历：当时的背景和目标是什么、你具体做了什么、结果如何，以及你从中学到了什么？"

