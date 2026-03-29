"""面试记录（interview_records）。"""

from __future__ import annotations

import json
import logging
from typing import Any

from app.pg.connection import get_pg_connection
from app.pg.repositories.profiles import ensure_profile_row

logger = logging.getLogger(__name__)


def insert_interview_record(
    user_id: str,
    session_id: str,
    interview_mode: str,
    jd_excerpt: str | None,
) -> None:
    ensure_profile_row(user_id)
    conn = get_pg_connection()
    if conn is None:
        return
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO interview_records
                        (user_id, session_id, interview_mode, jd_excerpt, status)
                    VALUES (%s::uuid, %s, %s, %s, 'in_progress')
                    ON CONFLICT (session_id) DO NOTHING
                    """,
                    (user_id, session_id, interview_mode, jd_excerpt),
                )
    except Exception as e:
        logger.warning("insert_interview_record: %s", e)
    finally:
        conn.close()


def complete_interview_record(
    session_id: str,
    weak_points_json: dict[str, Any] | None,
    summary_json: dict[str, Any] | None,
) -> None:
    conn = get_pg_connection()
    if conn is None:
        return
    wj = json.dumps(weak_points_json or {}, ensure_ascii=False)
    sj = json.dumps(summary_json or {}, ensure_ascii=False)
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE interview_records
                    SET status = 'completed',
                        completed_at = NOW(),
                        weak_points_json = %s::jsonb,
                        summary_json = %s::jsonb
                    WHERE session_id = %s
                    """,
                    (wj, sj, session_id),
                )
    except Exception as e:
        logger.warning("complete_interview_record: %s", e)
    finally:
        conn.close()


def list_interview_records(
    user_id: str,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[dict[str, Any]]:
    conn = get_pg_connection()
    if conn is None:
        return []
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id::text, session_id, interview_mode, jd_excerpt, status,
                           weak_points_json::text, summary_json::text,
                           created_at, completed_at
                    FROM interview_records
                    WHERE user_id = %s::uuid
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                    """,
                    (user_id, limit, offset),
                )
                rows = cur.fetchall()
                out: list[dict[str, Any]] = []
                for r in rows or []:
                    def _j(s: str | None) -> Any:
                        if not s:
                            return None
                        try:
                            return json.loads(s)
                        except Exception:
                            return None

                    out.append(
                        {
                            "id": r[0],
                            "session_id": r[1],
                            "interview_mode": r[2],
                            "jd_excerpt": r[3],
                            "status": r[4],
                            "weak_points": _j(r[5]),
                            "summary": _j(r[6]),
                            "created_at": r[7].isoformat() if r[7] else None,
                            "completed_at": r[8].isoformat() if r[8] else None,
                        }
                    )
                return out
    except Exception as e:
        logger.warning("list_interview_records: %s", e)
        return []
    finally:
        conn.close()
