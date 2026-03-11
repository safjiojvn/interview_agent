"""Interview evaluation orchestration."""

from __future__ import annotations

from typing import Any

from app.services.llm.evaluator import generate_interview_evaluation_llm


def generate_interview_evaluation(
    session_id: str,
    jd: str,
    resume: str | dict[str, Any],
    qa_list: list[tuple[str, str | None]],
) -> dict[str, Any]:
    data = generate_interview_evaluation_llm(jd=jd, resume=resume, qa_list=qa_list)
    return {"session_id": session_id, **data}

