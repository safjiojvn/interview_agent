"""Interview evaluation orchestration."""

from __future__ import annotations

import hashlib
from typing import Any

from app.services.llm.evaluator import generate_interview_evaluation_llm


_evaluation_cache: dict[str, dict[str, Any]] = {}


def _qa_fingerprint(qa_list: list[tuple[str, str | None]]) -> str:
    """
    Create a stable fingerprint for invalidating cached evaluations.
    Only answered QA pairs are included.
    """
    h = hashlib.sha256()
    for q, a in qa_list:
        if not a:
            continue
        h.update(q.encode("utf-8", errors="ignore"))
        h.update(b"\0")
        h.update(a.encode("utf-8", errors="ignore"))
        h.update(b"\0")
    return h.hexdigest()


def generate_interview_evaluation(
    session_id: str,
    jd: str,
    resume: str | dict[str, Any],
    qa_list: list[tuple[str, str | None]],
) -> dict[str, Any]:
    fp = _qa_fingerprint(qa_list)
    cached = _evaluation_cache.get(session_id)
    if cached and cached.get("_qa_fp") == fp:
        # return a shallow copy to avoid accidental mutation
        data = {k: v for k, v in cached.items() if k != "_qa_fp"}
        return data

    data = generate_interview_evaluation_llm(jd=jd, resume=resume, qa_list=qa_list)
    result = {"session_id": session_id, **data}
    _evaluation_cache[session_id] = {"_qa_fp": fp, **result}
    return result

