"""单题评估相关提示词。"""

from __future__ import annotations

from typing import Literal


QuestionType = Literal["technical", "behavioral"]


def single_answer_eval_instructions() -> str:
    return (
        "你是面试评估助手。"
        "仅输出合法 JSON（不要 Markdown/代码块/额外说明）。"
        "JSON 内所有评价与建议文字统一使用第三人称“候选人/其/该候选人”，"
        "不要使用第二人称“你/你的/你在...”。"
    )


def _technical_eval_framework() -> str:
    return """【技术题评估框架】请按以下维度评分（权重已标注），综合给出 0-100 分：

| 维度 | 权重 | 考察要点 |
|------|------|----------|
| 正确性 | 40% | 核心知识点准确；边界条件/异常处理周全；复杂度分析正确 |
| 深度与广度 | 25% | 底层原理理解；多方案对比；技术选型思考 |
| 沟通与表达 | 20% | 结构化呈现；术语准确；清晰度 |
| 工程化思维 | 15% | 可扩展性/可维护性；测试/监控/上线考量 |

【与终局技术雷达 5 维度对齐】本题主要影响的 1-2 个终局技术维度（可用中文名或 key）。请把维度信息写在 dimension_scores 中，不要写进逐题复盘字段（score/evaluation/improvement）：
- language_core（语言核心）
- data_structure_algorithm（数据结构与算法）
- system_design（系统设计）
- network_concurrency（网络与并发）
- engineering_tools（工程与工具）

评分锚点：
- 90-100：完全正确，有深度，工程化思维充分
- 75-89：核心正确，深度或广度略有不足
- 60-74：部分正确，有明显漏洞或缺失
- <60：严重错误或无法作答"""


def _behavioral_eval_framework() -> str:
    return """【行为/情境题评估框架】请按以下维度评分（权重已标注），综合给出 0-100 分：

| 维度 | 权重 | 考察要点 |
|------|------|----------|
| 结构化表达 | 30% | STAR 原则完整；逻辑链条清晰；简洁不跑题 |
| 岗位匹配度 | 30% | 案例与岗位相关；展现能力契合 JD；个人贡献清晰 |
| 量化结果 | 25% | 具体数据支撑；结果可验证；说明实际价值 |
| 反思成长 | 15% | 困难与应对；复盘总结；方法论沉淀 |

【与终局非技术雷达 5 维度对齐】本题主要影响的 1-2 个终局非技术维度（可用中文名或 key）。请把维度信息写在 dimension_scores 中，不要写进逐题复盘字段（score/evaluation/improvement）：
- self_awareness（自我认知）
- learning_ability（学习能力）
- project_retrospective（项目复盘）
- teamwork（团队协作）
- stress_resistance（抗压能力）

评分锚点：
- 90-100：STAR 完整，数据充分，匹配度高，深刻反思
- 75-89：结构完整，有数据，匹配度一般
- 60-74：结构混乱，缺乏数据，或匹配度较低
- <60：未按 STAR 回答，内容空洞或答非所问"""


def _get_eval_instructions(question_type: str) -> str:
    if question_type == "technical":
        return _technical_eval_framework()
    return _behavioral_eval_framework()


def build_single_answer_eval_prompt(
    *,
    agent_label: str,
    phase: str,
    jd: str,
    resume_text: str,
    question: str,
    answer: str,
    question_type: QuestionType = "behavioral",
) -> str:
    type_display = "技术题" if question_type == "technical" else "行为/情境题"
    return f"""面试官类型：{agent_label}
环节：{phase}
题目类型：{type_display}

岗位描述：
{jd[:1500]}

简历摘要：
{resume_text[:2000]}

问题：
{question}

候选人回答：
{answer}

{_get_eval_instructions(question_type)}

请输出 JSON（不要任何其他文字）。逐题复盘仅使用以下 4 个字段（必须全有）：
- score：0-100 的数字分数
- evaluation：评估要点（解释为什么这么打分、关键优缺点是什么、亮点不足有哪些，1-3 句）
- improvement：优化建议（本题的回答应该如何优化，具体可操作，1-3 条合并成一段）
- answer：不用输出（系统已知，后端会写入候选人回答全文）
不要输出多余字段，不要遗漏任何字段。

除复盘用字段外，补充输出“维度与得分”，用于终局评估报告参考（请选择 1-2 个最相关的终局维度，并给出 0-10 的分数，允许 1 位小数）：
{{
  "score": 本题 0-100 分,
  "evaluation": "评估要点（用于终局报告逐题展示）",
  "improvement": "优化建议（用于终局报告逐题展示）",
  "evidence": "终局评估依据（1-2句，提炼该回答中可支撑评分与维度判断的关键事实，不要写建议）",
  "dimension_scores": {{
    "dimension_key": 0-10 分
  }}
}}"""

