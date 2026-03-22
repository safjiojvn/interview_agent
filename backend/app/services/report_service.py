"""终局评估编排：调用 LLM、渲染 Markdown、可选缓存与本地落盘。"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from app.config import settings
from app.services.evaluator import generate_interview_evaluation_llm
from app.services.report_markdown import build_interview_report_markdown

_evaluation_cache: dict[str, dict[str, Any]] = {}

#当同一个session被多次请求评估时，如果问答内容没变，可以直接返回缓存结果。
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

#将Markdown报告保存到本地文件
def _maybe_write_local_markdown(session_id: str, markdown: str) -> str | None:
    base = settings.EVAL_REPORT_DIR
    if not base:
        return None
    path = Path(base) / f"interview_report_{session_id}.md"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(markdown, encoding="utf-8")
        return str(path.resolve())
    except Exception:
        return None


def generate_interview_evaluation(
    session_id: str,
    jd: str,
    resume: str | dict[str, Any],
    resume_url: str | None,
    qa_items: list[dict[str, Any]],
) -> dict[str, Any]:
    fp = _qa_fingerprint(qa_items)
    cached = _evaluation_cache.get(session_id)
    if cached and cached.get("_qa_fp") == fp:
        return {k: v for k, v in cached.items() if k != "_qa_fp"}

    data = generate_interview_evaluation_llm(
        jd=jd,
        resume=resume,
        resume_url=resume_url,
        qa_items=qa_items,
    )
    md = build_interview_report_markdown({**data, "session_id": session_id})
    local_path = _maybe_write_local_markdown(session_id, md)
    result = {
        "session_id": session_id,
        **data,
        "report_markdown": md,
    }
    if local_path:
        result["report_saved_path"] = local_path
    _evaluation_cache[session_id] = {"_qa_fp": fp, **result}
    return result
