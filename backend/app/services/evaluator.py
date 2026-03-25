"""终局综合评估：结合全量问答与单题异步评估结果生成结构化报告。"""

from __future__ import annotations

import json
from typing import Any

from app.services.llm_provider import LLM_NOT_CONFIGURED_HINT, try_create_deepseek_model
from app.services.resume_text import format_resume_for_prompt

TECHNICAL_DIMS = [
    "language_core",#语言核心能力
    "data_structure_algorithm",#数据结构与算法
    "system_design",#系统设计
    "network_concurrency",#网络与并发
    "engineering_tools",#工程工具使用
]

NON_TECHNICAL_DIMS = [
    "self_awareness",#自我认知
    "learning_ability",#学习能力
    "project_retrospective",#项目复盘能力
    "teamwork",# 团队协作
    "stress_resistance",#抗压能力
]

_evaluator_agent: Any = None

#单例模式：如果已初始化，直接返回缓存的实例
def _init_evaluator_agent() -> Any:
    global _evaluator_agent
    if _evaluator_agent is not None:
        return _evaluator_agent
    try:
        from agno.agent import Agent  # type: ignore
    except Exception:
        return None
    model = try_create_deepseek_model()
    if model is None:
        return None
    try:
        _evaluator_agent = Agent(
            name="FinalReportEvaluator",
            model=model,
            instructions=(
                "你是一位专业的互联网行业面试评估专家。"
                "你在评估的是求职者（面试者）。"
                "所有评价/建议必须使用第二人称：你/你的/你在...，不要使用“候选人/面试者”作主语。"
                "只输出结构化 JSON，不要输出任何其他文字。"
            ),
        )
        return _evaluator_agent
    except Exception:
        return None


def get_evaluator_agent() -> Any:
    return _init_evaluator_agent()

#从LLM响应中提取JSON
def _parse_json_from_response(content: str) -> dict[str, Any]:
    raw = (content or "").strip()
    if raw.startswith("```json"):
        raw = raw[7:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    return json.loads(raw.strip())

#限制分数在0-100范围内，保留一位小数。
def _clip_score(v: float) -> float:
    return round(max(0.0, min(100.0, float(v))), 1)

#限制维度分数在0-10范围内，保留一位小数。
def _clip_dim(v: float) -> float:
    return round(max(0.0, min(10.0, float(v))), 1)


def _build_interview_replay_from_async(answered_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """逐题复盘数据全部来自异步单题评估（async_evaluation）"""
    out: list[dict[str, Any]] = []
    for item in answered_items:
        q = item.get("question") or ""
        a = item.get("answer") or ""
        raw_ev = item.get("async_evaluation")
        ev = raw_ev if isinstance(raw_ev, dict) else {}
        score_raw = ev.get("score_0_100")
        try:
            score = _clip_score(float(score_raw)) if score_raw is not None else 0.0
        except (TypeError, ValueError):
            score = 0.0
        ans_sum = (ev.get("answer_summary") or "").strip()
        if not ans_sum:
            ans_sum = (a[:300] + "...") if len(a) > 300 else (a or "")
        imp = (ev.get("improvement_suggestion") or ev.get("suggestions") or "").strip()
        opt = (ev.get("eval_merge") or ev.get("summary") or "").strip()
        out.append(
            {
                "question": q,
                "answer_summary": ans_sum,
                "score": score,
                "improvement_suggestion": imp,
                "evaluation": str(ev.get("summary", "")),
                "optimization_note": opt,
            }
        )
    return out


#核心评估函数
def generate_interview_evaluation_llm(
    *,
    jd: str,
    resume: str | dict[str, Any],
    resume_url: str | None,
    qa_items: list[dict[str, Any]],
) -> dict[str, Any]:
    answered_items = [item for item in qa_items if item.get("answer")]
    if not answered_items:
        raise ValueError("没有已回答的问题，无法生成评估。")

    agent = get_evaluator_agent()
    if agent is None:
        raise RuntimeError(f"评估 Agent 未初始化。{LLM_NOT_CONFIGURED_HINT}")

    resume_text = format_resume_for_prompt(resume)
    link_line = f"\n简历链接：{resume_url}" if resume_url else ""

    interview_replay = _build_interview_replay_from_async(answered_items)

    replay_summary = "\n".join(
        f"题{i+1} 得分{item['score']} 摘要:{str(item['answer_summary'])[:80]}"
        for i, item in enumerate(interview_replay)
    )

    report_prompt = f"""你是一位互联网行业面试评估专家。请根据以下面试与复盘信息，输出：综合得分(0-100)、技术雷达五维度(0-10)、非技术雷达五维度(0-10)、各维度一句简评、总点评与综合提升建议。

【岗位描述】
{jd[:1500]}
{link_line}

【你的简历】
{resume_text[:2500]}

【面试复盘摘要】
{replay_summary}

技术五维度（0-10 分）：语言核心(language_core)、数据结构与算法(data_structure_algorithm)、系统设计(system_design)、网络与并发(network_concurrency)、工程与工具(engineering_tools)。
非技术五维度（0-10 分）：自我认知(self_awareness)、学习能力(learning_ability)、项目复盘(project_retrospective)、团队协作(teamwork)、抗压能力(stress_resistance)。

请严格按照以下 JSON 格式输出，不要添加任何其他文字。ability_analysis 中每个 key 对应维度一句中文简评（勿写长文）。

写作口径要求：在 JSON 内的所有文字字段中，主语必须使用第二人称“你/你的/你在...”，不要使用“候选人/面试者”作主语。
{{
  "overall_score": 78.5,
  "technical_radar": {{
    "language_core": 7,
    "data_structure_algorithm": 7,
    "system_design": 6,
    "network_concurrency": 6,
    "engineering_tools": 7
  }},
  "non_technical_radar": {{
    "self_awareness": 7,
    "learning_ability": 7,
    "project_retrospective": 6,
    "teamwork": 7,
    "stress_resistance": 6
  }},
  "ability_analysis": {{
    "technical": {{
      "language_core": "…",
      "data_structure_algorithm": "…",
      "system_design": "…",
      "network_concurrency": "…",
      "engineering_tools": "…"
    }},
    "non_technical": {{
      "self_awareness": "…",
      "learning_ability": "…",
      "project_retrospective": "…",
      "teamwork": "…",
      "stress_resistance": "…"
    }}
  }},
  "dimension_commentary": {{
    "technical_overview": "用两三句话概括技术维度整体表现",
    "non_technical_overview": "用两三句话概括非技术维度整体表现"
  }},
  "final_summary": {{
    "total_comment": "总体评价，200字左右",
    "comprehensive_suggestions": "综合建议：你后续应如何提升，200字左右"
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
    technical_radar = {k: _clip_dim(tr.get(k, 0)) for k in TECHNICAL_DIMS}
    non_technical_radar = {k: _clip_dim(nr.get(k, 0)) for k in NON_TECHNICAL_DIMS}

    ab = data2.get("ability_analysis") or {}
    ab_tech = ab.get("technical") or {}
    ab_non = ab.get("non_technical") or {}
    ability_analysis = {
        "technical": {k: (ab_tech.get(k) or "") for k in TECHNICAL_DIMS},
        "non_technical": {k: (ab_non.get(k) or "") for k in NON_TECHNICAL_DIMS},
    }

    dim_c = data2.get("dimension_commentary") or {}
    dimension_commentary = {
        "technical_overview": dim_c.get("technical_overview") or "",
        "non_technical_overview": dim_c.get("non_technical_overview") or "",
    }

    fs = data2.get("final_summary") or {}
    final_summary = {
        "total_comment": fs.get("total_comment") or "",
        "comprehensive_suggestions": fs.get("comprehensive_suggestions") or fs.get("improvement_suggestions") or "",
    }

    return {
        "overall_score": overall_score,
        "technical_radar": technical_radar,
        "non_technical_radar": non_technical_radar,
        "ability_analysis": ability_analysis,
        "dimension_commentary": dimension_commentary,
        "interview_replay": interview_replay,
        "final_summary": final_summary,
        "resume_url": resume_url,
        "jd": jd,
    }
