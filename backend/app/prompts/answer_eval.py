"""单题评估相关提示词。"""

from __future__ import annotations


def single_answer_eval_instructions() -> str:
    return (
        "你是面试评估助手。"
        "仅输出合法 JSON（不要 Markdown/代码块/额外说明）。"
        "JSON 内所有评价与建议文字统一使用第三人称“候选人/其/该候选人”，"
        "不要使用第二人称“你/你的/你在...”。"
    )


def build_single_answer_eval_prompt(
    *,
    agent_label: str,
    phase: str,
    jd: str,
    resume_text: str,
    question: str,
    answer: str,
) -> str:
    return f"""面试官类型：{agent_label}
环节：{phase}

岗位描述：
{jd[:1500]}

简历摘要：
{resume_text[:2000]}

问题：
{question}

候选人回答：
{answer}

请输出 JSON。除复盘用字段外，仍需保留要点与建议：
{{
  "summary": "回答要点概括（中文）",
  "strengths": "亮点",
  "gaps": "不足或风险点",
  "suggestions": "可操作的改进建议",
  "score_0_100": 本题 0-100 分,
  "answer_summary": "用户回答的简洁摘要（用于终局报告，1-3 句）",
  "improvement_suggestion": "针对本题的具体优化建议（可与 suggestions 互补，报告逐题展示用）",
  "eval_merge": "结合现场回答与上述判断的一句话综合结论"
}}"""

