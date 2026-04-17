"""LLM evaluator service for end-to-end interview evaluation."""

from __future__ import annotations

import json
import os
from typing import TYPE_CHECKING, Any, Iterator

from dotenv import load_dotenv

from app.services.llm.interviewer import format_resume_for_prompt

if TYPE_CHECKING:
    from agno.agent import Agent, RunResponse  # pragma: no cover
else:
    Agent = Any  # type: ignore[misc,assignment]


TECHNICAL_DIMS = [
    "language_core",
    "data_structure_algorithm",
    "system_design",
    "network_concurrency",
    "engineering_tools",
]

NON_TECHNICAL_DIMS = [
    "self_awareness",
    "learning_ability",
    "project_retrospective",
    "teamwork",
    "stress_resistance",
]

_evaluator_agent: Agent | None = None


def _init_evaluator_agent() -> Agent | None:
    global _evaluator_agent
    if _evaluator_agent is not None:
        return _evaluator_agent

    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        return None

    try:
        from agno.agent import Agent  # type: ignore
        from agno.models.deepseek import DeepSeek  # type: ignore
    except Exception:
        return None

    try:
        model = DeepSeek(id="deepseek-chat", api_key=api_key, timeout=10)
        _evaluator_agent = Agent(
            name="Evaluator",
            model=model,
            instructions="你是一位专业的互联网行业面试评估专家，擅长从技术与非技术多维度评估候选人，并输出结构化 JSON。",
        )
        return _evaluator_agent
    except Exception:
        return None


def get_evaluator_agent() -> Agent | None:
    return _init_evaluator_agent()


def _parse_json_from_response(content: str) -> dict[str, Any]:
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


def analyze_answer_and_report(
    user_answer: str,
    *,
    question_asked: str | None = None,
    jd: str | None = None,
    resume: str | dict[str, Any] | Any | None = None,
) -> str:
    """
    使用评估 Agent 对单道回答生成简洁分析报告（供 /analyze-answer-report 使用）。
    """
    agent = get_evaluator_agent()
    if agent is None:
        raise RuntimeError(
            "评估 Agent 未初始化，无法生成分析报告。请配置 DEEPSEEK_API_KEY 并确保 Agno 可正常加载。"
        )

    parts = ["【用户回答】", user_answer]
    if question_asked:
        parts.extend(["\n【面试官所问问题】", question_asked])
    if jd:
        parts.extend(["\n【岗位描述】", jd])
    if resume:
        resume_text = format_resume_for_prompt(resume)
        parts.extend(["\n【候选人简历】", resume_text])
    context = "\n".join(parts)

    prompt = f"""你是一位互联网技术面试评估专家。请根据以下面试片段信息，写一份简洁的分析报告。

{context}

请按下面结构输出一份分析报告（使用中文）：
1. 回答要点概括
2. 与岗位/问题的匹配度评价
3. 亮点与不足
4. 改进建议

只输出报告正文，不要其他开场白或结束语。"""

    response = agent.run(prompt)
    return (response.content or "").strip() if response.content else ""


def analyze_answer_and_report_stream(
    user_answer: str,
    *,
    question_asked: str | None = None,
    jd: str | None = None,
    resume: str | dict[str, Any] | Any | None = None,
) -> Iterator[str]:
    """
    流式生成分析报告，按文本块依次 yield，适合用于 StreamingResponse。
    """
    agent = get_evaluator_agent()
    if agent is None:
        raise RuntimeError(
            "评估 Agent 未初始化，无法生成分析报告。请配置 DEEPSEEK_API_KEY 并确保 Agno 可正常加载。"
        )

    parts = ["【用户回答】", user_answer]
    if question_asked:
        parts.extend(["\n【面试官所问问题】", question_asked])
    if jd:
        parts.extend(["\n【岗位描述】", jd])
    if resume:
        resume_text = format_resume_for_prompt(resume)
        parts.extend(["\n【候选人简历】", resume_text])
    context = "\n".join(parts)

    prompt = f"""你是一位互联网技术面试评估专家。请根据以下面试片段信息，写一份简洁的分析报告。

{context}

请按下面结构输出一份分析报告（使用中文）：
1. 回答要点概括
2. 与岗位/问题的匹配度评价
3. 亮点与不足
4. 改进建议

只输出报告正文，不要其他开场白或结束语。"""

    # 依赖 agno 支持 stream=True；如果失败则退化为一次性输出
    try:
        for chunk in agent.run(prompt, stream=True):  # type: ignore[arg-type]
            # RunResponse 可能为空或无 content
            text = getattr(chunk, "content", None)
            if text:
                yield text
    except Exception:
        full = analyze_answer_and_report(
            user_answer,
            question_asked=question_asked,
            jd=jd,
            resume=resume,
        )
        yield full


def generate_interview_evaluation_llm(
    *,
    jd: str,
    resume: str | dict[str, Any],
    qa_items: list[dict[str, Any]],
) -> dict[str, Any]:
    answered_items = [item for item in qa_items if item.get("answer")]
    if not answered_items:
        raise ValueError("没有已回答的问题，无法生成评估。")

    agent = get_evaluator_agent()
    if agent is None:
        raise RuntimeError("评估 Agent 未初始化。请配置 DEEPSEEK_API_KEY 并确保 Agno 可正常加载。")

    resume_text = format_resume_for_prompt(resume)

    qa_context: list[str] = []
    for i, item in enumerate(answered_items, 1):
        q = item.get("question") or ""
        a = item.get("answer") or ""
        meta = item.get("meta") or {}
        domain = meta.get("domain") or "unknown"
        is_follow_up = bool(meta.get("is_follow_up", False))
        reason = meta.get("question_plan_reason") or ""
        target_caps = meta.get("target_capabilities") or []
        ans_preview = a[:800] + ("..." if len(a) > 800 else "")

        qa_context.append(
            "\n".join(
                [
                    f"问题{i}（领域: {domain}，是否追问: {is_follow_up}，能力标签: {target_caps}）",
                    f"原问题：{q}",
                    f"出题思路（来自 Director）：{reason}",
                    f"回答{i}：{ans_preview}",
                ]
            )
        )
    qa_block = "\n\n".join(qa_context)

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

    interview_replay: list[dict[str, Any]] = []
    for i, item in enumerate(answered_items):
        q = item.get("question") or ""
        a = item.get("answer") or ""
        meta = item.get("meta") or {}
        plan_reason = meta.get("question_plan_reason") or ""
        if i < len(replay_raw):
            r = replay_raw[i]
            question_intent = r.get("question_intent") or plan_reason or ""
            answer_summary = r.get("answer_summary") or (
                (a[:300] + "..." if (a and len(a) > 300) else (a or ""))
            )
            interview_replay.append(
                {
                    "question": r.get("question") or q,
                    "question_intent": question_intent,
                    "answer_summary": answer_summary,
                    "score": _clip_score(float(r.get("score", 0))),
                    "improvement_suggestion": r.get("improvement_suggestion") or "",
                }
            )
        else:
            interview_replay.append(
                {
                    "question": q,
                    "question_intent": plan_reason,
                    "answer_summary": (a or "")[:300] + ("..." if len(a or "") > 300 else ""),
                    "score": 0.0,
                    "improvement_suggestion": "",
                }
            )

    replay_summary = "\n".join(
        f"题{i+1} 得分{item['score']} 摘要:{item['answer_summary'][:80]}..."
        for i, item in enumerate(interview_replay)
    )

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
非技术雷达五维度（0-100）：自我认知(self_awareness)、学习能力(learning_ability)、项目复盘能力(project_retrospective)、团队协作能力(teamwork)、抗压能力(stress_resistance)。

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
    "project_retrospective": 75,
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
      "project_retrospective": "...",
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
        "overall_score": overall_score,
        "technical_radar": technical_radar,
        "non_technical_radar": non_technical_radar,
        "ability_analysis": ability_analysis,
        "interview_replay": interview_replay,
        "final_summary": final_summary,
        "dimension_commentary": {
            "technical_overview": "技术层面总体表现良好，详见各维度分析。",
            "non_technical_overview": "非技术层面表现稳定，详见各维度分析。",
        },
        "report_markdown": _generate_markdown_report(
            overall_score, technical_radar, non_technical_radar,
            ability_analysis, interview_replay, final_summary, jd
        ),
        "jd": jd,
        "resume_url": "",
    }


def _generate_markdown_report(
    overall_score: float,
    technical_radar: dict[str, float],
    non_technical_radar: dict[str, float],
    ability_analysis: dict[str, Any],
    interview_replay: list[dict[str, Any]],
    final_summary: dict[str, Any],
    jd: str,
) -> str:
    tech_labels = {
        "language_core": "语言核心功底",
        "data_structure_algorithm": "数据结构与算法",
        "system_design": "系统设计与架构",
        "network_concurrency": "网络编程与并发",
        "engineering_tools": "工程实践与工具链",
    }
    nontech_labels = {
        "self_awareness": "自我认知",
        "learning_ability": "学习能力",
        "project_retrospective": "项目复盘能力",
        "teamwork": "团队协作能力",
        "stress_resistance": "抗压能力",
    }

    md = ["# 面试评估报告\n"]
    md.append(f"## 综合得分：{overall_score}\n")

    if jd:
        md.append("## 岗位描述\n")
        md.append(f"{jd}\n")

    md.append("## 技术能力雷达\n")
    for k, label in tech_labels.items():
        score = technical_radar.get(k, 0)
        md.append(f"- {label}：{score} 分\n")
    md.append("\n")

    md.append("## 非技术能力雷达\n")
    for k, label in nontech_labels.items():
        score = non_technical_radar.get(k, 0)
        md.append(f"- {label}：{score} 分\n")
    md.append("\n")

    if ability_analysis.get("technical"):
        md.append("## 技术能力分析\n")
        for k, label in tech_labels.items():
            text = ability_analysis["technical"].get(k, "")
            if text:
                md.append(f"### {label}\n{text}\n")
        md.append("\n")

    if ability_analysis.get("non_technical"):
        md.append("## 非技术能力分析\n")
        for k, label in nontech_labels.items():
            text = ability_analysis["non_technical"].get(k, "")
            if text:
                md.append(f"### {label}\n{text}\n")
        md.append("\n")

    if interview_replay:
        md.append("## 面试问答复盘\n")
        for i, item in enumerate(interview_replay, 1):
            md.append(f"### 问题 {i}（得分：{item.get('score', 0)}）\n")
            md.append(f"**问题：** {item.get('question', '')}\n\n")
            md.append(f"**回答摘要：** {item.get('answer_summary', '')}\n\n")
            suggestion = item.get('improvement_suggestion', '')
            if suggestion:
                md.append(f"**改进建议：** {suggestion}\n\n")
        md.append("\n")

    if final_summary.get("total_comment"):
        md.append("## 综合评语\n")
        md.append(f"{final_summary['total_comment']}\n\n")

    if final_summary.get("improvement_suggestions"):
        md.append("## 个人提升建议\n")
        md.append(f"{final_summary['improvement_suggestions']}\n")

    return "".join(md)

