"""面试结束后写入 Postgres 记录并更新用户薄弱画像。"""

from __future__ import annotations

import logging

from typing import Any

from app.pg.repositories import interview_records, profiles
from app.services.weakness_extractor import extract_weak_points_from_session

logger = logging.getLogger(__name__)


def _should_persist_user(user_id: str | None) -> bool:
    if not user_id or user_id == "dev":
        return False
    return len(user_id) >= 32


def on_session_created(
    user_id: str | None,
    session_id: str,
    interview_mode: str,
    jd: str,
    job_id: str | None = None,
) -> None:
    if not _should_persist_user(user_id):
        return
    excerpt = (jd or "")[:4000]
    try:
        interview_records.insert_interview_record(
            str(user_id),
            session_id,
            interview_mode,
            excerpt,
            job_id=job_id,
        )
    except Exception as e:
        logger.warning("on_session_created: %s", e)


def on_interview_completed(session: Any) -> None:
    if session.phase.value != "completed":
        return
    uid = session.user_id
    if not _should_persist_user(uid):
        return
    try:
        weak = extract_weak_points_from_session(session.qa_history)
        summary = {
            "interview_mode": session.interview_mode,
            "question_count": len(session.qa_history),
            "phase": session.phase.value,
        }
        interview_records.complete_interview_record(
            session.session_id,
            weak,
            summary,
        )
        profiles.merge_weakness_summary(
            str(uid),
            {
                "technical_keywords": weak.get("technical_keywords") or [],
                "behavioral_focus": weak.get("behavioral_focus") or [],
                "last_session_id": session.session_id,
                "notes": weak.get("notes") or "",
            },
        )
    except Exception as e:
        logger.warning("on_interview_completed: %s", e)
