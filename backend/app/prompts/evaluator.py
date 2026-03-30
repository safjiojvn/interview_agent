"""终局评估相关提示词。"""

from __future__ import annotations


def evaluator_agent_instructions() -> str:
    return (
        "你是一位专业的互联网行业面试评估专家。"
        "你在评估的是求职者（面试者）。"
        "所有评价/建议统一使用第三人称：候选人"
        "只输出结构化 JSON，不要输出任何其他文字。"
    )


def build_final_report_prompt(
    *,
    jd: str,
    resume_text: str,
    replay_summary: str,
) -> str:
    return f"""你是一位互联网行业面试评估专家。请根据以下面试与复盘信息，输出：综合得分(0-100)、技术雷达五维度(0-10)、非技术雷达五维度(0-10)、各维度一句简评、总点评与综合提升建议。

【岗位描述】
{jd[:1500]}

【候选人简历】
{resume_text[:2500]}

【面试复盘摘要】
{replay_summary}

技术五维度（0-10 分）：语言核心(language_core)、数据结构与算法(data_structure_algorithm)、系统设计(system_design)、网络与并发(network_concurrency)、工程与工具(engineering_tools)。
非技术五维度（0-10 分）：自我认知(self_awareness)、学习能力(learning_ability)、项目复盘(project_retrospective)、团队协作(teamwork)、抗压能力(stress_resistance)。

请严格按照以下 JSON 格式输出，不要添加任何其他文字。ability_analysis 中每个 key 对应维度一句中文简评（勿写长文）。

写作口径要求：在 JSON 内的所有文字字段中，主语统一使用第三人称“候选人/其/该候选人”，不要使用第二人称“你/你的/你在...”。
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
    "total_comment": "总体评价，200字左右。你在本次模拟面试中的语音表现非常出色，语速、节奏与语调控制得当，展现出自信与专业。仅在少数衔接处出现轻微语速加快或句尾音调下降，建议适当加入停顿、稳定收束语气，整体表达已接近优秀水平。",
    "comprehensive_suggestions": "综合建议：候选人后续应如何提升，可分段阐述，短期提升建议、中期提升建议、长期提升建议。400字左右"
  }}
}}"""

