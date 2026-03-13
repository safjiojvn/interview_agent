"""
Director Orchestrator：整场面试“提问策略”编排器。

根据图中设计，Director 被拆为两个子 Agent：
- Director Agent1（技术面试官/技术策略）：负责专业知识/技能考察的提问策略与深挖链路
- Director Agent2（非技术面试官/行为面策略）：负责行为面/项目复盘/软技能考察的提问策略与深挖链路

本模块负责把两个 Director 的策略建议合并，供 Interviewer Agent 参考生成“下一题”。
"""

from __future__ import annotations

from typing import Any

from .director_behavioral import suggest_behavioral_direction
from .director_technical import suggest_technical_direction

def suggest_next_question_plan(
    *,
    jd: str,
    resume: str | dict[str, Any],
    history_text: str,
    current_count: int,
    remaining: int,
) -> dict[str, Any]:
    """
    Director Supervisor：基于 JD/简历 + 历史问答 + 感知结果，选择本轮 active director，
    并返回结构化 question_plan。

    返回结构示例：
    {
      "chosen_domain": "technical" | "non_technical",
      "question_plan": { ... tech 或 non-tech 的 plan ... },
      "alt_plan": { ... 另一侧的 plan ... },
      "supervisor_reason": "为什么选择这一侧来提问",
    }
    """
    # Director Supervisor 的决策不依赖感知信号（perception_struct）。
    # 采用简单轮换策略：偶数题偏技术，奇数题偏非技术。
    preferred = "technical" if current_count % 2 == 0 else "non_technical"

    # 优化：先根据策略选择 active director，只调用一次 LLM；
    # 若该侧未生成有效问题，再调用另一侧兜底。
    chosen_domain = preferred
    chosen_plan: dict[str, Any] = {}
    alt_plan: dict[str, Any] = {}

    if preferred == "technical":
        chosen_plan = (
            suggest_technical_direction(
                jd=jd,
                resume=resume,
                history_text=history_text,
                current_count=current_count,
                remaining=remaining,
            )
            or {}
        )
        if not chosen_plan.get("question_draft"):
            alt_plan = (
                suggest_behavioral_direction(
                    jd=jd,
                    resume=resume,
                    history_text=history_text,
                    current_count=current_count,
                    remaining=remaining,
                )
                or {}
            )
            if alt_plan.get("question_draft"):
                chosen_domain = "non_technical"
                chosen_plan, alt_plan = alt_plan, chosen_plan
    else:
        chosen_plan = (
            suggest_behavioral_direction(
                jd=jd,
                resume=resume,
                history_text=history_text,
                current_count=current_count,
                remaining=remaining,
            )
            or {}
        )
        if not chosen_plan.get("question_draft"):
            alt_plan = (
                suggest_technical_direction(
                    jd=jd,
                    resume=resume,
                    history_text=history_text,
                    current_count=current_count,
                    remaining=remaining,
                )
                or {}
            )
            if alt_plan.get("question_draft"):
                chosen_domain = "technical"
                chosen_plan, alt_plan = alt_plan, chosen_plan

    if not chosen_plan:
        # 两侧都没给出有效问题时，返回空 plan，调用方自行兜底
        return {
            "chosen_domain": "unknown",
            "question_plan": {},
            "alt_plan": {},
            "supervisor_reason": "两个 Director 均未能生成有效问题计划。",
        }

    if chosen_domain == "technical":
        reason = "当前题目以技术考察为主，结合岗位要求与进度优先选择技术面试官提问。"
    else:
        reason = "本轮优先通过行为面/软技能题目补足非技术维度，形成技术与非技术的合理覆盖。"

    return {
        "chosen_domain": chosen_domain,
        "question_plan": chosen_plan,
        "alt_plan": alt_plan,
        "supervisor_reason": reason,
    }

