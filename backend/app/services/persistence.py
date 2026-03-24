"""会话与报告持久化：Postgres。"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from app.config import settings

logger = logging.getLogger(__name__)

_pg_init_done = False


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _get_pg_conn() -> Any | None:
    if not settings.POSTGRES_DSN:
        return None
    try:
        import psycopg  # type: ignore

        return psycopg.connect(settings.POSTGRES_DSN)
    except Exception as e:
        logger.warning("Postgres 不可用，降级为仅内存: %s", e)
        return None


def init_persistence() -> None:
    """初始化连接并确保表结构存在。"""
    global _pg_init_done
    if _pg_init_done:
        return
    _pg_init_done = True
    conn = _get_pg_conn()
    if conn is None:
        return
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS interview_sessions (
                        session_id TEXT PRIMARY KEY,
                        payload JSONB NOT NULL,
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS interview_reports (
                        session_id TEXT NOT NULL,
                        qa_fingerprint TEXT NOT NULL,
                        payload JSONB NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        PRIMARY KEY (session_id, qa_fingerprint)
                    )
                    """
                )
    except Exception as e:
        logger.warning("初始化 Postgres 表失败: %s", e)
    finally:
        conn.close()


def save_session(session_id: str, payload: dict[str, Any]) -> None:
    raw = json.dumps(payload, ensure_ascii=False)
    conn = _get_pg_conn()
    if conn is None:
        return
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO interview_sessions (session_id, payload, updated_at)
                    VALUES (%s, %s::jsonb, %s)
                    ON CONFLICT (session_id)
                    DO UPDATE SET payload = EXCLUDED.payload, updated_at = EXCLUDED.updated_at
                    """,
                    (session_id, raw, _utc_now()),
                )
    except Exception as e:
        logger.warning("写入 Postgres 会话失败: %s", e)
    finally:
        conn.close()


def load_session(session_id: str) -> dict[str, Any] | None:
    conn = _get_pg_conn()
    if conn is None:
        return None
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT payload::text FROM interview_sessions WHERE session_id = %s",
                    (session_id,),
                )
                row = cur.fetchone()
                if not row:
                    return None
                raw = row[0]
                return json.loads(raw)
    except Exception as e:
        logger.warning("读取 Postgres 会话失败: %s", e)
        return None
    finally:
        conn.close()


def save_report(session_id: str, qa_fingerprint: str, payload: dict[str, Any]) -> None:
    raw = json.dumps(payload, ensure_ascii=False)
    conn = _get_pg_conn()
    if conn is None:
        return
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO interview_reports (session_id, qa_fingerprint, payload, created_at)
                    VALUES (%s, %s, %s::jsonb, %s)
                    ON CONFLICT (session_id, qa_fingerprint)
                    DO UPDATE SET payload = EXCLUDED.payload
                    """,
                    (session_id, qa_fingerprint, raw, _utc_now()),
                )
    except Exception as e:
        logger.warning("写入 Postgres 报告失败: %s", e)
    finally:
        conn.close()


def load_report(session_id: str, qa_fingerprint: str) -> dict[str, Any] | None:
    conn = _get_pg_conn()
    if conn is None:
        return None
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT payload::text
                    FROM interview_reports
                    WHERE session_id = %s AND qa_fingerprint = %s
                    """,
                    (session_id, qa_fingerprint),
                )
                row = cur.fetchone()
                if not row:
                    return None
                raw = row[0]
                return json.loads(raw)
    except Exception as e:
        logger.warning("读取 Postgres 报告失败: %s", e)
        return None
    finally:
        conn.close()
