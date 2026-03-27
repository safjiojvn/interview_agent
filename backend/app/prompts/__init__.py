"""集中管理 LLM 提示词（prompts）。

约定：
- 提示词只做“文案与约束”聚合；业务逻辑仍在 services 层。
- 尽量保持提示词原文稳定，避免无意改变模型行为。
"""

from .answer_eval import build_single_answer_eval_prompt, single_answer_eval_instructions
from .behavioral import (
    behavioral_agent_instructions,
    build_behavioral_polish_prompt,
    build_transition_from_technical_prompt,
    build_behavioral_scenario_prompt,
)
from .evaluator import evaluator_agent_instructions, build_final_report_prompt
from .resume_parser import resume_parser_instructions, build_resume_structure_prompt
from .technical import (
    technical_agent_instructions,
    build_opening_message_prompt,
    build_technical_polish_prompt,
    build_tech_stack_question_prompt,
    build_project_grilling_prompt,
)

__all__ = [
    "technical_agent_instructions",
    "build_opening_message_prompt",
    "build_technical_polish_prompt",
    "build_tech_stack_question_prompt",
    "build_project_grilling_prompt",
    "behavioral_agent_instructions",
    "build_behavioral_polish_prompt",
    "build_transition_from_technical_prompt",
    "build_behavioral_scenario_prompt",
    "single_answer_eval_instructions",
    "build_single_answer_eval_prompt",
    "evaluator_agent_instructions",
    "build_final_report_prompt",
    "resume_parser_instructions",
    "build_resume_structure_prompt",
]

