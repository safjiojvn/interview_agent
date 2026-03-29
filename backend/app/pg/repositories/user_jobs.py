"""用户保存的岗位（用于面试记录关联与按岗统计）。"""

from __future__ import annotations

import logging
from typing import Any

from app.pg.connection import get_pg_connection
from app.pg.repositories.profiles import ensure_profile_row

logger = logging.getLogger(__name__)


def create_user_job(user_id: str, title: str, jd_text: str | None) -> str | None:
    """返回 job id（UUID 字符串），失败返回 None。"""
    ensure_profile_row(user_id)
    conn = get_pg_connection()
    if conn is None:
        return None
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO user_jobs (user_id, title, jd_text, updated_at)
                    VALUES (%s::uuid, %s, %s, NOW())
                    RETURNING id::text
                    """,
                    (user_id, (title or "").strip()[:500], jd_text),
                )
                row = cur.fetchone()
                return str(row[0]) if row else None
    except Exception as e:
        logger.warning("create_user_job: %s", e)
        return None
    finally:
        conn.close()


def list_user_jobs(user_id: str, *, limit: int = 50) -> list[dict[str, Any]]:
    conn = get_pg_connection()
    if conn is None:
        return []
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id::text, title, jd_text, created_at, updated_at
                    FROM user_jobs
                    WHERE user_id = %s::uuid
                    ORDER BY updated_at DESC
                    LIMIT %s
                    """,
                    (user_id, limit),
                )
                rows = cur.fetchall() or []
                out: list[dict[str, Any]] = []
                for r in rows:
                    out.append(
                        {
                            "id": r[0],
                            "title": r[1] or "",
                            "jd_text": r[2],
                            "created_at": r[3].isoformat() if r[3] else None,
                            "updated_at": r[4].isoformat() if r[4] else None,
                        }
                    )
                return out
    except Exception as e:
        logger.warning("list_user_jobs: %s", e)
        return []
    finally:
        conn.close()


def get_user_job(user_id: str, job_id: str) -> dict[str, Any] | None:
    conn = get_pg_connection()
    if conn is None:
        return None
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id::text, title, jd_text, created_at, updated_at
                    FROM user_jobs
                    WHERE id = %s::uuid AND user_id = %s::uuid
                    """,
                    (job_id, user_id),
                )
                row = cur.fetchone()
                if not row:
                    return None
                return {
                    "id": row[0],
                    "title": row[1] or "",
                    "jd_text": row[2],
                    "created_at": row[3].isoformat() if row[3] else None,
                    "updated_at": row[4].isoformat() if row[4] else None,
                }
    except Exception as e:
        logger.warning("get_user_job: %s", e)
        return None
    finally:
        conn.close()
