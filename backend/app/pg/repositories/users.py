"""用户账号（users 表）。"""

from __future__ import annotations

import logging
from typing import Any

from app.pg.connection import get_pg_connection

logger = logging.getLogger(__name__)


def create_user(phone: str, password_hash: str, display_name: str) -> str | None:
    """插入用户，返回 id（UUID 字符串）。手机号冲突时返回 None。"""
    conn = get_pg_connection()
    if conn is None:
        return None
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (phone, password_hash, display_name)
                    VALUES (%s, %s, %s)
                    RETURNING id::text
                    """,
                    (phone, password_hash, display_name.strip() or ""),
                )
                row = cur.fetchone()
                return str(row[0]) if row else None
    except Exception as e:
        err = str(e).lower()
        if "unique" in err or "duplicate" in err:
            return None
        logger.warning("创建用户失败: %s", e)
        return None
    finally:
        conn.close()


def get_user_by_phone(phone: str) -> dict[str, Any] | None:
    conn = get_pg_connection()
    if conn is None:
        return None
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id::text, phone, password_hash, display_name
                    FROM users
                    WHERE phone = %s
                    """,
                    (phone,),
                )
                row = cur.fetchone()
                if not row:
                    return None
                return {
                    "id": row[0],
                    "phone": row[1],
                    "password_hash": row[2],
                    "display_name": row[3] or "",
                }
    except Exception as e:
        logger.warning("按手机号查询用户失败: %s", e)
        return None
    finally:
        conn.close()


def get_user_by_id(user_id: str) -> dict[str, Any] | None:
    conn = get_pg_connection()
    if conn is None:
        return None
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id::text, phone, password_hash, display_name
                    FROM users
                    WHERE id = %s::uuid
                    """,
                    (user_id,),
                )
                row = cur.fetchone()
                if not row:
                    return None
                return {
                    "id": row[0],
                    "phone": row[1],
                    "password_hash": row[2],
                    "display_name": row[3] or "",
                }
    except Exception as e:
        logger.warning("按 id 查询用户失败: %s", e)
        return None
    finally:
        conn.close()
