"""面试记录（interview_records）与聚合统计。"""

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
    job_id: str | None = None,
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
                        (user_id, session_id, interview_mode, jd_excerpt, status, job_id)
                    VALUES (%s::uuid, %s, %s, %s, 'in_progress', %s)
                    ON CONFLICT (session_id) DO NOTHING
                    """,
                    (
                        user_id,
                        session_id,
                        interview_mode,
                        jd_excerpt,
                        job_id if job_id else None,
                    ),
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
                        duration_seconds = GREATEST(
                            0,
                            FLOOR(
                                EXTRACT(EPOCH FROM (NOW() - created_at))
                            )::INTEGER
                        ),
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


def update_overall_score(session_id: str, overall_score: float | None) -> None:
    """终局评估生成后写入综合分（0–100）。"""
    if overall_score is None:
        return
    try:
        score = float(overall_score)
    except (TypeError, ValueError):
        return
    score = max(0.0, min(100.0, score))
    conn = get_pg_connection()
    if conn is None:
        return
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE interview_records
                    SET overall_score = %s
                    WHERE session_id = %s
                    """,
                    (score, session_id),
                )
    except Exception as e:
        logger.warning("update_overall_score: %s", e)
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
                           created_at, completed_at, job_id::text, duration_seconds,
                           overall_score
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
                            "job_id": r[9],
                            "duration_seconds": r[10],
                            "overall_score": float(r[11]) if r[11] is not None else None,
                        }
                    )
                return out
    except Exception as e:
        logger.warning("list_interview_records: %s", e)
        return []
    finally:
        conn.close()


def get_aggregate_stats(user_id: str) -> dict[str, Any]:
    """用户维度汇总：总次数、全真/练习、总时长、练习时长、最高分；按岗位聚合。"""
    conn = get_pg_connection()
    if conn is None:
        return _empty_stats()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        COUNT(*)::bigint AS total_sessions,
                        COUNT(*) FILTER (WHERE status = 'completed')::bigint AS completed_sessions,
                        COUNT(*) FILTER (
                            WHERE status = 'completed' AND interview_mode = 'full'
                        )::bigint AS full_completed,
                        COUNT(*) FILTER (
                            WHERE status = 'completed' AND interview_mode = 'practice'
                        )::bigint AS practice_completed,
                        COALESCE(
                            SUM(duration_seconds) FILTER (WHERE status = 'completed'),
                            0
                        )::bigint AS total_duration_seconds,
                        COALESCE(
                            SUM(duration_seconds) FILTER (
                                WHERE status = 'completed' AND interview_mode = 'practice'
                            ),
                            0
                        )::bigint AS practice_duration_seconds,
                        COALESCE(
                            SUM(duration_seconds) FILTER (
                                WHERE status = 'completed' AND interview_mode = 'full'
                            ),
                            0
                        )::bigint AS full_duration_seconds,
                        MAX(overall_score) FILTER (WHERE status = 'completed') AS highest_score
                    FROM interview_records
                    WHERE user_id = %s::uuid
                    """,
                    (user_id,),
                )
                row = cur.fetchone()
                if not row:
                    return _empty_stats()
                cur.execute(
                    """
                    SELECT
                        r.job_id::text,
                        j.title,
                        COUNT(*)::bigint AS interview_count,
                        COALESCE(
                            SUM(r.duration_seconds) FILTER (WHERE r.status = 'completed'),
                            0
                        )::bigint AS duration_seconds_sum,
                        MAX(r.overall_score) FILTER (WHERE r.status = 'completed') AS max_score
                    FROM interview_records r
                    LEFT JOIN user_jobs j ON j.id = r.job_id
                    WHERE r.user_id = %s::uuid AND r.job_id IS NOT NULL
                    GROUP BY r.job_id, j.title
                    ORDER BY interview_count DESC
                    """,
                    (user_id,),
                )
                job_rows = cur.fetchall() or []
                by_job: list[dict[str, Any]] = []
                for jr in job_rows:
                    by_job.append(
                        {
                            "job_id": jr[0],
                            "job_title": (jr[1] or "") if jr[1] else "",
                            "interview_count": int(jr[2] or 0),
                            "completed_duration_seconds_sum": int(jr[3] or 0),
                            "highest_score": float(jr[4]) if jr[4] is not None else None,
                        }
                    )
                return {
                    "total_sessions": int(row[0] or 0),
                    "completed_sessions": int(row[1] or 0),
                    "full_mode_completed": int(row[2] or 0),
                    "practice_mode_completed": int(row[3] or 0),
                    "total_duration_seconds": int(row[4] or 0),
                    "practice_duration_seconds": int(row[5] or 0),
                    "full_duration_seconds": int(row[6] or 0),
                    "highest_overall_score": float(row[7]) if row[7] is not None else None,
                    "by_job": by_job,
                }
    except Exception as e:
        logger.warning("get_aggregate_stats: %s", e)
        return _empty_stats()
    finally:
        conn.close()


def _empty_stats() -> dict[str, Any]:
    return {
        "total_sessions": 0,
        "completed_sessions": 0,
        "full_mode_completed": 0,
        "practice_mode_completed": 0,
        "total_duration_seconds": 0,
        "practice_duration_seconds": 0,
        "full_duration_seconds": 0,
        "highest_overall_score": None,
        "by_job": [],
    }
