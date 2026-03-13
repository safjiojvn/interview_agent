"""Interview workflow orchestration based on Agno Workflow.

作用：把感知 Agent + Director Supervisor 串成一个“小型工作流”，为会话层
生成本轮的 question_plan 与感知结果。

顶层「谁来提问、问什么」的决策仍然由 Director Supervisor（`services/llm/director.py`）
负责；本模块只是把多 Agent 组装成一个可复用的工作流节点。
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from app.services.llm.director import suggest_next_question_plan
from app.services.llm.perception import analyze_perception_signals

if TYPE_CHECKING:
    from agno.workflow import Workflow  # pragma: no cover
else:
    Workflow = object


class InterviewWorkflow(Workflow):
    """Agno Workflow glue for one interview turn.

    当前只暴露一个辅助方法 `plan_next_question`, 供 service 层调用。
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:  # pragma: no cover - thin wrapper
        super().__init__(*args, **kwargs)  # type: ignore[misc]

    def plan_next_question(
        self,
        *,
        jd: str,
        resume: str | dict[str, Any] | Any,
        history_text: str,
        current_count: int,
        remaining: int,
        perception_signals: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """运行一轮“小型工作流”，返回下一题的 question_plan 和上下文。"""
        # 1) 感知层：把非语言信号转成结构化感知结果
        perception = analyze_perception_signals(
            signals=perception_signals or {},
        )

        # 2) Director Supervisor：综合 JD/简历 + 历史问答，选定本轮 active director
        plan_result = suggest_next_question_plan(
            jd=jd,
            resume=resume,
            history_text=history_text,
            current_count=current_count,
            remaining=remaining,
        )

        return {
            "question_plan": plan_result.get("question_plan") or {},
            "chosen_domain": plan_result.get("chosen_domain") or "unknown",
            "supervisor_reason": plan_result.get("supervisor_reason") or "",
            "perception": perception,
        }


def plan_next_question_with_workflow(
    *,
    jd: str,
    resume: str | dict[str, Any] | Any,
    history_text: str,
    current_count: int,
    remaining: int,
    perception_signals: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """供 service 层调用的便捷函数。

    内部实例化一个 `InterviewWorkflow` 并调用 `plan_next_question`。
    这样做可以在未来继续扩展为真正的多节点 Workflow，而不影响调用方。
    """
    try:
        wf = InterviewWorkflow(debug_mode=False)  # type: ignore[call-arg]
    except Exception:
        # 即使缺少 agno.workflow 依赖，也不影响整体流程：直接退化为函数级 orchestration。
        class _DummyWorkflow:  # noqa: N801
            def plan_next_question(self, **kwargs: Any) -> dict[str, Any]:
                return InterviewWorkflow().plan_next_question(**kwargs)  # type: ignore[misc]

        wf = _DummyWorkflow()  # type: ignore[assignment]

    return wf.plan_next_question(
        jd=jd,
        resume=resume,
        history_text=history_text,
        current_count=current_count,
        remaining=remaining,
        perception_signals=perception_signals,
    )

