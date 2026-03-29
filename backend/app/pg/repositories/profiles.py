"""用户画像（user_profiles）。"""

from __future__ import annotations

import json
import logging
from typing import Any

from app.pg.connection import get_pg_connection

logger = logging.getLogger(__name__)


def ensure_profile_row(user_id: str) -> None:
    conn = get_pg_connection()
    if conn is None:
        return
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO user_profiles (user_id)
                    VALUES (%s::uuid)
                    ON CONFLICT (user_id) DO NOTHING
                    """,
                    (user_id,),
                )
    except Exception as e:
        logger.warning("ensure_profile_row: %s", e)
    finally:
        conn.close()


def get_profile(user_id: str) -> dict[str, Any] | None:
    conn = get_pg_connection()
    if conn is None:
        return None
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT user_id::text, avatar_url, bio,
                           weakness_summary::text, updated_at
                    FROM user_profiles
                    WHERE user_id = %s::uuid
                    """,
                    (user_id,),
                )
                row = cur.fetchone()
                if not row:
                    return None
                ws = row[3]
                try:
                    weakness = json.loads(ws) if ws else {}
                except Exception:
                    weakness = {}
                return {
                    "user_id": row[0],
                    "avatar_url": row[1],
                    "bio": row[2],
                    "weakness_summary": weakness,
                    "updated_at": row[4].isoformat() if row[4] else "",
                }
    except Exception as e:
        logger.warning("get_profile: %s", e)
        return None
    finally:
        conn.close()


def update_profile(
    user_id: str,
    *,
    avatar_url: str | None = None,
    bio: str | None = None,
) -> bool:
    ensure_profile_row(user_id)
    conn = get_pg_connection()
    if conn is None:
        return False
    try:
        with conn:
            with conn.cursor() as cur:
                sets: list[str] = []
                params: list[Any] = []
                if avatar_url is not None:
                    sets.append("avatar_url = %s")
                    params.append(avatar_url)
                if bio is not None:
                    sets.append("bio = %s")
                    params.append(bio)
                if not sets:
                    return True
                sets.append("updated_at = NOW()")
                params.append(user_id)
                cur.execute(
                    f"""
                    UPDATE user_profiles SET {", ".join(sets)}
                    WHERE user_id = %s::uuid
                    """,
                    params,
                )
                return cur.rowcount >= 0
    except Exception as e:
        logger.warning("update_profile: %s", e)
        return False
    finally:
        conn.close()


def merge_weakness_summary(user_id: str, patch: dict[str, Any]) -> None:
    """将本次面试提取的薄弱点合并进 weakness_summary JSON。"""
    ensure_profile_row(user_id)
    conn = get_pg_connection()
    if conn is None:
        return
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT weakness_summary
                    FROM user_profiles
                    WHERE user_id = %s::uuid
                    """,
                    (user_id,),
                )
                row = cur.fetchone()
                base: dict[str, Any] = {}
                if row and row[0] is not None:
                    raw = row[0]
                    if isinstance(raw, dict):
                        base = dict(raw)
                    elif isinstance(raw, str):
                        try:
                            base = json.loads(raw)
                        except Exception:
                            base = {}
                tech = list(base.get("technical_keywords") or [])
                beh = list(base.get("behavioral_focus") or [])
                for k in patch.get("technical_keywords") or []:
                    if k and k not in tech:
                        tech.append(k)
                for k in patch.get("behavioral_focus") or []:
                    if k and k not in beh:
                        beh.append(k)
                base["technical_keywords"] = tech[-24:]
                base["behavioral_focus"] = beh[-16:]
                if patch.get("last_session_id"):
                    base["last_session_id"] = patch["last_session_id"]
                try:
                    base["history_count"] = int(base.get("history_count") or 0) + 1
                except Exception:
                    base["history_count"] = 1
                if patch.get("notes"):
                    base["notes"] = str(patch["notes"])[:2000]
                raw_json = json.dumps(base, ensure_ascii=False)
                cur.execute(
                    """
                    UPDATE user_profiles
                    SET weakness_summary = %s::jsonb, updated_at = NOW()
                    WHERE user_id = %s::uuid
                    """,
                    (raw_json, user_id),
                )
    except Exception as e:
        logger.warning("merge_weakness_summary: %s", e)
    finally:
        conn.close()


def get_practice_focus_for_user(user_id: str) -> dict[str, Any]:
    """练习模式选题用：技术关键词 + 行为侧重。"""
    p = get_profile(user_id)
    if not p:
        return {"technical_keywords": [], "behavioral_focus": [], "text_blob": ""}
    ws = p.get("weakness_summary") or {}
    tech = list(ws.get("technical_keywords") or [])
    beh = list(ws.get("behavioral_focus") or [])
    parts: list[str] = []
    if tech:
        parts.append("技术薄弱相关：" + "、".join(tech[:12]))
    if beh:
        parts.append("软实力侧重：" + "、".join(beh[:8]))
    return {
        "technical_keywords": tech,
        "behavioral_focus": beh,
        "text_blob": " ".join(parts),
    }
