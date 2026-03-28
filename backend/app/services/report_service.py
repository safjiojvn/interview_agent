"""终局评估编排：调用 LLM、渲染 Markdown、内存缓存。报告由 API 返回供客户端（如手机 APP）自行保存或展示。"""

from __future__ import annotations

import hashlib
from typing import Any

from app.services.evaluator import generate_interview_evaluation_llm
from app.services.persistence import load_report, save_report
from app.services.report_markdown import build_interview_report_markdown

_evaluation_cache: dict[str, dict[str, Any]] = {}


def _qa_fingerprint(qa_items: list[dict[str, Any]]) -> str:
    h = hashlib.sha256()
    for item in qa_items:
        q = item.get("question") or ""
        a = item.get("answer") or ""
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
    resume_url: str | None,
    pressure_mode: str | None,
    qa_items: list[dict[str, Any]],
) -> dict[str, Any]:
    fp = _qa_fingerprint(qa_items)
    cached = _evaluation_cache.get(session_id)
    if cached and cached.get("_qa_fp") == fp:
        return {k: v for k, v in cached.items() if k != "_qa_fp"}
    persisted = load_report(session_id, fp)
    if persisted:
        _evaluation_cache[session_id] = {"_qa_fp": fp, **persisted}
        return persisted

    data = generate_interview_evaluation_llm(
        jd=jd,
        resume=resume,
        resume_url=resume_url,
        qa_items=qa_items,
    )
    md = build_interview_report_markdown(
        {
            **data,
            "session_id": session_id,
            "pressure_mode": pressure_mode,
        }
    )
    result = {
        "session_id": session_id,
        **data,
        "pressure_mode": pressure_mode,
        "report_markdown": md,
    }
    _evaluation_cache[session_id] = {"_qa_fp": fp, **result}
    save_report(session_id, fp, result)
    return result
