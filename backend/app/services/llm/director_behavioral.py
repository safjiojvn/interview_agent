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
        "你是 Director Agent2（非技术面试官/行为面策略）。"
        "你不直接输出最终题目原文，而是为 Interviewer Agent 制定行为面与软技能的提问策略："
        "1）围绕候选人项目经历、团队协作、冲突处理、抗压、学习成长、自我认知等维度；"
        "2）优先使用 STAR（Situation/Task/Action/Result）框架规划追问链路；"
        "3）给出 3-5 层深挖方向，帮助面试官从“描述”追问到“证据/复盘/反思/影响”；"
        "4）给出可用于识别夸大、归因偏差、沟通问题的观察点。"
        "输出中文策略建议，条理清晰，避免写出完整题目原文。"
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
) -> dict[str, Any]:
    """返回非技术/行为面的 question_plan。"""
    agent = get_director_behavior_agent()
    if agent is None:
        return {}

    resume_text = format_resume_for_prompt(resume)
    rag_hint = rag_behavior_context(jd=jd, resume_text=resume_text, history_text=history_text)

    prompt = f"""你是 Director Agent2（非技术面试官/行为面策略），负责为下一题生成【行为面/软技能提问计划】。

【岗位描述】
{jd}

【候选人简历】
{resume_text}

【已发生的问答（按时间顺序）】
{history_text}

【进度信息】
当前已提问题数：{current_count}，剩余题数上限约：{remaining}。

【行为面知识增强（RAG，可能为空）】
{rag_hint or "（暂无检索到的增强要点，可忽略。）"}

请你输出一个 JSON 对象，严格遵循以下格式（字段不能省略，可以用空字符串或空数组）：
{{
  "domain": "non_technical",
  "question_draft": "给候选人的问题草稿（行为面/软技能方向，将来会再做语言润色）",
  "reason": "出这道题的理由，后续用于评估报告和候选人复盘",
  "star_plan": [
    "S：情境如何设定/引导",
    "T：任务/目标如何明确",
    "A：行为/行动要追问到什么程度",
    "R：结果与复盘要追问哪些要点"
  ],
  "target_capabilities": [
    "teamwork",
    "stress_resistance"
  ],
  "is_follow_up": true,
  "is_final_question": false
}}

要求：
- 只输出 JSON，不要任何解释文字；
- question_draft 必须是一个可以直接对候选人发问的问题句子；不要写“请讲一个例子”这种元指令，需要完整问题。"""

    try:
        response = agent.run(prompt)
        plan = _parse_json_from_response(response.content or "")
        if isinstance(plan, dict):
            plan.setdefault("domain", "non_technical")
            return plan
    except Exception:
        pass

    return {
        "domain": "non_technical",
        "question_draft": "",
        "reason": "",
        "star_plan": [],
        "target_capabilities": [],
        "is_follow_up": False,
        "is_final_question": False,
    }

