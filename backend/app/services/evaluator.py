"""终局综合评估：结合全量问答与单题异步评估结果生成结构化报告。"""

from __future__ import annotations

import json
from typing import Any

from app.services.llm_provider import LLM_NOT_CONFIGURED_HINT, try_create_deepseek_model
from app.services.resume_text import format_resume_for_prompt
from app.prompts.evaluator import build_final_report_prompt, evaluator_agent_instructions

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
            instructions=evaluator_agent_instructions(),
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


def _replay_five_fields_from_async_ev(ev: dict[str, Any]) -> dict[str, Any]:
    """与 API 逐题复盘一致的三个评分字段（不含 question/answer）。"""
    score_raw = ev.get("score")
    if score_raw is None:
        score_raw = ev.get("score_0_100")
    try:
        score = _clip_score(float(score_raw)) if score_raw is not None else 0.0
    except (TypeError, ValueError):
        score = 0.0
    imp = (ev.get("improvement") or ev.get("improvement_suggestion") or ev.get("suggestions") or "").strip()
    return {
        "score": score,
        "evaluation": str(ev.get("evaluation") or ev.get("summary") or ""),
        "improvement": imp,
    }


def _build_interview_replay_from_async(answered_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """逐题复盘来自 async_evaluation；含追问时顶层字段仅主问，segments 仅含各次追问（不含主问）。"""
    out: list[dict[str, Any]] = []
    for item in answered_items:
        meta = item.get("meta") or {}
        segs = meta.get("segments")
        if isinstance(segs, list) and len(segs) > 1:
            main_seg = segs[0]
            if not str(main_seg.get("answer") or "").strip():
                continue
            ev_m = main_seg.get("async_evaluation")
            main_fields = _replay_five_fields_from_async_ev(ev_m if isinstance(ev_m, dict) else {})
            seg_out: list[dict[str, Any]] = []
            for seg in segs[1:]:
                if not str(seg.get("answer") or "").strip():
                    continue
                ev = seg.get("async_evaluation")
                evd = ev if isinstance(ev, dict) else {}
                fields = _replay_five_fields_from_async_ev(evd)
                seg_out.append(
                    {
                        "question": str(seg.get("question") or ""),
                        "answer": str(seg.get("answer") or ""),
                        "score": fields["score"],
                        "evaluation": fields["evaluation"],
                        "improvement": fields["improvement"],
                    }
                )
            out.append(
                {
                    "question": str(main_seg.get("question") or ""),
                    "answer": str(main_seg.get("answer") or ""),
                    "score": main_fields["score"],
                    "evaluation": main_fields["evaluation"],
                    "improvement": main_fields["improvement"],
                    "segments": seg_out,
                }
            )
            continue
        q = item.get("question") or ""
        a = item.get("answer") or ""
        raw_ev = item.get("async_evaluation")
        ev = raw_ev if isinstance(raw_ev, dict) else {}
        fields = _replay_five_fields_from_async_ev(ev)
        out.append(
            {
                "question": q,
                "answer": a,
                "score": fields["score"],
                "evaluation": fields["evaluation"],
                "improvement": fields["improvement"],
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

    interview_replay = _build_interview_replay_from_async(answered_items)

    replay_summary_lines: list[str] = []
    for i, item in enumerate(answered_items):
        meta = item.get("meta") or {}
        segs = meta.get("segments")
        if isinstance(segs, list) and len(segs) > 1:
            for j, seg in enumerate(segs):
                if not str(seg.get("answer") or "").strip():
                    continue
                ev_raw = seg.get("async_evaluation")
                ev = ev_raw if isinstance(ev_raw, dict) else {}
                question = str(seg.get("question") or "")[:120]
                dim_scores = ev.get("dimension_scores")
                dim_str = ""
                if isinstance(dim_scores, dict) and dim_scores:
                    dim_str = f" 维度:{str(dim_scores)[:120]}"
                score = ev.get("score") if ev.get("score") is not None else ev.get("score_0_100", "")
                key_points = str(ev.get("evaluation") or ev.get("summary") or "")[:80]
                evidence = str(ev.get("evidence") or "")[:120]
                tag = "主问" if j == 0 else f"追问{j}"
                replay_summary_lines.append(
                    f"题{i+1}-{tag} 题目:{question} 得分:{score} 要点:{key_points} 依据:{evidence}{dim_str}"
                )
            continue
        ev_raw = item.get("async_evaluation")
        ev = ev_raw if isinstance(ev_raw, dict) else {}
        question = str(item.get("question") or "")[:120]
        dim_scores = ev.get("dimension_scores")
        dim_str = ""
        if isinstance(dim_scores, dict) and dim_scores:
            dim_str = f" 维度:{str(dim_scores)[:120]}"
        score = ev.get("score") if ev.get("score") is not None else item.get("score", "")
        key_points = str(ev.get("evaluation") or ev.get("summary") or "")[:80]
        evidence = str(ev.get("evidence") or "")[:120]
        replay_summary_lines.append(
            f"题{i+1} 题目:{question} 得分:{score} 要点:{key_points} 依据:{evidence}{dim_str}"
        )
    replay_summary = "\n".join(replay_summary_lines)

    report_prompt = build_final_report_prompt(
        jd=jd,
        resume_text=resume_text,
        replay_summary=replay_summary,
    )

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
