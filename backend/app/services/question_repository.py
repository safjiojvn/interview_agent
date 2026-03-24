"""题库检索：从 MySQL 题表加载技术/行为问题。"""

from __future__ import annotations

import asyncio
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from urllib.parse import unquote, urlparse

import asyncmy

from app.config import settings
from app.services.resume_text import format_resume_for_prompt

_KEYWORD_STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "this",
    "that",
    "have",
    "will",
    "your",
    "you",
    "java",
}


def _parse_mysql_url() -> dict[str, Any]:
    if not settings.DATABASE_URL:
        raise RuntimeError("未配置 DATABASE_URL，无法检索数据库题库。")
    parsed = urlparse(settings.DATABASE_URL)
    if parsed.scheme not in {"mysql+asyncmy", "mysql"}:
        raise RuntimeError("DATABASE_URL 不是受支持的 MySQL 地址。")
    db_name = parsed.path.lstrip("/")
    if not db_name:
        raise RuntimeError("DATABASE_URL 缺少数据库名。")
    return {
        "host": parsed.hostname or "127.0.0.1",
        "port": parsed.port or 3306,
        "user": unquote(parsed.username or ""),
        "password": unquote(parsed.password or ""),
        "db": db_name,
        "autocommit": True,
        "charset": "utf8mb4",
    }


def _extract_tech_keywords(jd: str, resume: str | dict[str, Any]) -> list[str]:
    resume_text = format_resume_for_prompt(resume)
    text = f"{jd}\n{resume_text}".lower()
    # 兼容 python/c++/c#/node.js/k8s、以及 2-6 字中文技术词。
    candidates = re.findall(r"[a-z][a-z0-9+#\.-]{1,24}|[\u4e00-\u9fff]{2,6}", text)
    deduped: list[str] = []
    seen: set[str] = set()
    for token in candidates:
        t = token.strip("._-")
        if len(t) < 2:
            continue
        if t in _KEYWORD_STOPWORDS:
            continue
        if t in seen:
            continue
        seen.add(t)
        deduped.append(t)
        if len(deduped) >= 24:
            break
    return deduped


async def _query_questions(sql: str, params: tuple[Any, ...]) -> list[str]:
    cfg = _parse_mysql_url()
    conn = await asyncmy.connect(**cfg)
    try:
        async with conn.cursor() as cur:
            await cur.execute(sql, params)
            rows = await cur.fetchall()
            out: list[str] = []
            for row in rows:
                if not row:
                    continue
                q = str(row[0] or "").strip()
                if q:
                    out.append(q)
            return out
    finally:
        conn.close()


def _run_coro_sync(coro: Any) -> Any:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(lambda: asyncio.run(coro)).result()


async def retrieve_technical_questions_async(
    jd: str,
    resume: str | dict[str, Any],
    *,
    top_k: int = 6,
) -> list[str]:
    need = max(int(top_k), 1)
    keywords = _extract_tech_keywords(jd, resume)

    matched: list[str] = []
    if keywords:
        where = " OR ".join(["LOWER(tags) LIKE %s"] * len(keywords))
        sql_match = (
            "SELECT question FROM tech_question "
            "WHERE question IS NOT NULL AND question <> '' "
            f"AND ({where}) "
            "ORDER BY RAND() LIMIT %s"
        )
        like_params = tuple(f"%{kw.lower()}%" for kw in keywords)
        matched = await _query_questions(sql_match, like_params + (need,))

    if len(matched) >= need:
        return matched[:need]

    fill_count = need - len(matched)
    sql_fill = (
        "SELECT question FROM tech_question "
        "WHERE question IS NOT NULL AND question <> '' "
        "ORDER BY RAND() LIMIT %s"
    )
    filler = await _query_questions(sql_fill, (fill_count,))
    seen = set(matched)
    for q in filler:
        if q not in seen:
            matched.append(q)
            seen.add(q)
        if len(matched) >= need:
            break
    return matched[:need]


async def retrieve_behavioral_questions_async(
    jd: str,
    resume: str | dict[str, Any],
    *,
    top_k: int = 5,
) -> list[str]:
    del jd, resume
    need = max(int(top_k), 1)
    sql = (
        "SELECT question FROM notech_question "
        "WHERE question IS NOT NULL AND question <> '' "
        "ORDER BY RAND() LIMIT %s"
    )
    return await _query_questions(sql, (need,))


def retrieve_technical_questions(
    jd: str,
    resume: str | dict[str, Any],
    *,
    top_k: int = 6,
) -> list[str]:
    return _run_coro_sync(retrieve_technical_questions_async(jd, resume, top_k=top_k))


def retrieve_behavioral_questions(
    jd: str,
    resume: str | dict[str, Any],
    *,
    top_k: int = 5,
) -> list[str]:
    return _run_coro_sync(retrieve_behavioral_questions_async(jd, resume, top_k=top_k))
