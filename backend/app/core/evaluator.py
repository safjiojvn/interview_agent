"""
面试评估模块
根据整场面试会话生成评估结果：综合得分、技术/非技术雷达图、能力分析、面试复盘、总点评与提升建议。
前端仅通过「查看面试结果」接口获取，单题评估等逻辑均为内部调用。
"""
from __future__ import annotations

import json
import os
from typing import Any

from agno.agent import Agent
from agno.models.deepseek import DeepSeek
from dotenv import load_dotenv

from app.core.agent import _format_resume_for_prompt

# 技术雷达五维度（与 schema 一致）
TECHNICAL_DIMS = [
    "language_core",           # 语言核心功底
    "data_structure_algorithm",  # 数据结构与算法
    "system_design",           # 系统设计与架构
    "network_concurrency",     # 网络编程与并发
    "engineering_tools",       # 工程实践与工具链
]
# 非技术雷达五维度
NON_TECHNICAL_DIMS = [
    "self_awareness",          # 自我认知
    "learning_ability",        # 学习能力
    "career_professionalism",  # 职业规划职业素养
    "teamwork",                # 团队协作能力
    "stress_resistance",      # 抗压能力
]

_evaluator_agent: Agent | None = None


def _init_evaluator_agent() -> Agent | None:
    """初始化评估 Agent。"""
    global _evaluator_agent
    if _evaluator_agent is not None:
        return _evaluator_agent
    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        return None
    try:
        model = DeepSeek(id="deepseek-chat", api_key=api_key)
        _evaluator_agent = Agent(
            name="Evaluator",
            model=model,
            instructions="你是一位专业的互联网行业面试评估专家，擅长从技术与非技术多维度评估候选人，并输出结构化 JSON。",
        )
        return _evaluator_agent
    except Exception:
        return None


def get_evaluator_agent() -> Agent | None:
    """返回已初始化的评估 Agent。"""
    return _init_evaluator_agent()


def _parse_json_from_response(content: str) -> dict[str, Any]:
    """从 Agent 回复中提取 JSON，兼容 ```json ... ``` 包裹。"""
    raw = (content or "").strip()
    if raw.startswith("```json"):
        raw = raw[7:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    raw = raw.strip()
    return json.loads(raw)


def _clip_score(v: float) -> float:
    return round(max(0.0, min(100.0, float(v))), 1)


def generate_interview_evaluation(
    session_id: str,
    jd: str,
    resume: str | dict[str, Any],
    qa_list: list[tuple[str, str | None]],
) -> dict[str, Any]:
    """
    根据整场面试会话生成完整评估结果（内部实现，由路由根据 session 调用）。

    Args:
        session_id: 会话 ID
        jd: 岗位描述
        resume: 简历（字典或字符串）
        qa_list: 问答列表，每项 (question, answer)，answer 为 None 的会跳过

    Returns:
        符合 InterviewEvaluationResponse 的字典，包含：
        - session_id, overall_score
        - technical_radar, non_technical_radar
        - ability_analysis (technical / non_technical 各维度文字)
        - interview_replay (每道题：问题、出题思路、回答摘要、本题得分、优化建议)
        - final_summary (total_comment, improvement_suggestions)
    """
    answered = [(q, a) for q, a in qa_list if a]
    if not answered:
        raise ValueError("没有已回答的问题，无法生成评估。")

    agent = get_evaluator_agent()
    if agent is None:
        raise RuntimeError(
            "评估 Agent 未初始化。请配置 DEEPSEEK_API_KEY 并确保 Agno 可正常加载。"
        )

    resume_text = _format_resume_for_prompt(resume)
    # 构建问答上下文（控制长度，避免超长）
    qa_context = []
    for i, (q, a) in enumerate(answered, 1):
        ans_preview = (a or "")[:800] + ("..." if len(a or "") > 800 else "")
        qa_context.append(f"问题{i}：{q}\n回答{i}：{ans_preview}")
    qa_block = "\n\n".join(qa_context)

    # ---------- 第一步：面试复盘（每道题：问题、出题思路、回答摘要、本题得分、优化建议） ----------
    replay_prompt = f"""你是一位互联网行业面试评估专家。请根据以下面试内容，为每一道题输出：问题描述、出题思路、用户回答摘要、本题得分(0-100)、优化建议。

【岗位描述】
{jd[:1500]}

【候选人简历】
{resume_text[:2000]}

【面试问答】
{qa_block}

请严格按照以下 JSON 格式输出，不要添加任何其他文字。replay 数组顺序与上面问题顺序一致，每项包含 question, question_intent, answer_summary, score, improvement_suggestion。
{{
  "replay": [
    {{
      "question": "题目原文或简要描述",
      "question_intent": "出题思路说明",
      "answer_summary": "用户回答摘要",
      "score": 85,
      "improvement_suggestion": "本题优化建议"
    }}
  ]
}}"""

    try:
        resp1 = agent.run(replay_prompt)
        data1 = _parse_json_from_response(resp1.content or "")
        replay_raw = data1.get("replay") or []
    except Exception as e:
        raise RuntimeError(f"面试复盘生成失败: {e}") from e

    # 补齐 replay 条数与题目一致
    interview_replay = []
    for i, (q, a) in enumerate(answered):
        if i < len(replay_raw):
            r = replay_raw[i]
            interview_replay.append({
                "question": r.get("question") or q,
                "question_intent": r.get("question_intent") or "",
                "answer_summary": r.get("answer_summary") or (a[:300] + "..." if (a and len(a) > 300) else (a or "")),
                "score": _clip_score(float(r.get("score", 0))),
                "improvement_suggestion": r.get("improvement_suggestion") or "",
            })
        else:
            interview_replay.append({
                "question": q,
                "question_intent": "",
                "answer_summary": (a or "")[:300] + ("..." if len(a or "") > 300 else ""),
                "score": 0.0,
                "improvement_suggestion": "",
            })

    replay_summary = "\n".join(
        f"题{i+1} 得分{item['score']} 摘要:{item['answer_summary'][:80]}..."
        for i, item in enumerate(interview_replay)
    )

    # ---------- 第二步：综合得分、双雷达图、能力分析、总点评与提升建议 ----------
    tech_keys = ", ".join(TECHNICAL_DIMS)
    nontech_keys = ", ".join(NON_TECHNICAL_DIMS)
    report_prompt = f"""你是一位互联网行业面试评估专家。请根据以下面试与复盘信息，输出：综合得分、技术雷达五维度、非技术雷达五维度、能力分析文字、总点评与个人提升建议。

【岗位描述】
{jd[:1500]}

【候选人简历】
{resume_text[:2000]}

【面试复盘摘要】
{replay_summary}

技术雷达五维度（0-100）：语言核心功底(language_core)、数据结构与算法(data_structure_algorithm)、系统设计与架构(system_design)、网络编程与并发(network_concurrency)、工程实践与工具链(engineering_tools)。
非技术雷达五维度（0-100）：自我认知(self_awareness)、学习能力(learning_ability)、职业规划职业素养(career_professionalism)、团队协作能力(teamwork)、抗压能力(stress_resistance)。

请严格按照以下 JSON 格式输出，不要添加任何其他文字。ability_analysis.technical 的 key 为：{tech_keys}；ability_analysis.non_technical 的 key 为：{nontech_keys}。每个维度的值为一段中文评价文字。
{{
  "overall_score": 78.5,
  "technical_radar": {{
    "language_core": 80,
    "data_structure_algorithm": 75,
    "system_design": 82,
    "network_concurrency": 70,
    "engineering_tools": 85
  }},
  "non_technical_radar": {{
    "self_awareness": 80,
    "learning_ability": 85,
    "career_professionalism": 75,
    "teamwork": 82,
    "stress_resistance": 78
  }},
  "ability_analysis": {{
    "technical": {{
      "language_core": "对语言核心掌握较好...",
      "data_structure_algorithm": "...",
      "system_design": "...",
      "network_concurrency": "...",
      "engineering_tools": "..."
    }},
    "non_technical": {{
      "self_awareness": "...",
      "learning_ability": "...",
      "career_professionalism": "...",
      "teamwork": "...",
      "stress_resistance": "..."
    }}
  }},
  "final_summary": {{
    "total_comment": "整场面试的总点评，200字左右",
    "improvement_suggestions": "个人提升建议，200字左右"
  }}
}}"""

    try:
        resp2 = agent.run(report_prompt)
        data2 = _parse_json_from_response(resp2.content or "")
    except Exception as e:
        raise RuntimeError(f"综合评估报告生成失败: {e}") from e

    overall_score = _clip_score(float(data2.get("overall_score", 0)))
    tr = data2.get("technical_radar") or {}
    nr = data2.get("non_technical_radar") or {}
    technical_radar = {k: _clip_score(tr.get(k, 0)) for k in TECHNICAL_DIMS}
    non_technical_radar = {k: _clip_score(nr.get(k, 0)) for k in NON_TECHNICAL_DIMS}

    ab = data2.get("ability_analysis") or {}
    ab_tech = ab.get("technical") or {}
    ab_non = ab.get("non_technical") or {}
    ability_analysis = {
        "technical": {k: (ab_tech.get(k) or "") for k in TECHNICAL_DIMS},
        "non_technical": {k: (ab_non.get(k) or "") for k in NON_TECHNICAL_DIMS},
    }

    fs = data2.get("final_summary") or {}
    final_summary = {
        "total_comment": fs.get("total_comment") or "",
        "improvement_suggestions": fs.get("improvement_suggestions") or "",
    }

    return {
        "session_id": session_id,
        "overall_score": overall_score,
        "technical_radar": technical_radar,
        "non_technical_radar": non_technical_radar,
        "ability_analysis": ability_analysis,
        "interview_replay": interview_replay,
        "final_summary": final_summary,
    }
