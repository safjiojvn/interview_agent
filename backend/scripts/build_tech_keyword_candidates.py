import argparse
import asyncio
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import asyncmy
from dotenv import load_dotenv


def _parse_mysql_url(database_url: str) -> dict[str, Any]:
    parsed = urlparse(database_url)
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
}


def _tokenize_tags_for_keywords(tags: str) -> list[str]:
    s = str(tags or "").strip().lower()
    if not s:
        return []

    s = re.sub(r"[\[\]\(\){}\"]", " ", s)
    s = s.replace("\n", " ").replace("\r", " ")

    chunks = re.split(r"[,;|/，；、]+", s)
    out: list[str] = []
    seen: set[str] = set()
    for ch in chunks:
        ch = re.sub(r"\s+", " ", ch).strip()
        ch = ch.strip(" ._-")
        if len(ch) < 2:
            continue
        if ch in _KEYWORD_STOPWORDS:
            continue
        if ch in seen:
            continue
        seen.add(ch)
        out.append(ch)

    tokens = re.findall(r"[a-z][a-z0-9+#\.-]{1,24}|[\u4e00-\u9fff]{2,6}", s)
    for t in tokens:
        t2 = t.strip("._-")
        if len(t2) < 2 or t2 in _KEYWORD_STOPWORDS or t2 in seen:
            continue
        seen.add(t2)
        out.append(t2)

    return out


async def _run(database_url: str, scan_limit: int, top_n: int) -> list[str]:
    cfg = _parse_mysql_url(database_url)
    conn = await asyncmy.connect(**cfg)
    try:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT tags FROM tech_question WHERE tags IS NOT NULL AND tags <> '' LIMIT %s",
                (int(scan_limit),),
            )
            rows = await cur.fetchall()
    finally:
        conn.close()

    freq: Counter[str] = Counter()
    for tags in rows:
        for kw in _tokenize_tags_for_keywords(str(tags)):
            freq[kw] += 1

    if not freq:
        return []
    return [kw for kw, _ in freq.most_common(int(top_n))]


def main() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    load_dotenv(backend_dir / ".env")

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--database-url",
        dest="database_url",
        default=None,
        help="MySQL DATABASE_URL；不填则读取环境变量 DATABASE_URL。",
    )
    parser.add_argument("--scan-limit", type=int, default=20000, help="最多统计多少条 tags 行。")
    parser.add_argument("--top-n", type=int, default=160, help="输出候选词 TopN。")
    parser.add_argument(
        "--out",
        dest="out_file",
        default=str(backend_dir / ".cache" / "tech_keyword_candidates.json"),
        help="输出 JSON 文件路径。",
    )
    args = parser.parse_args()

    import os

    database_url = args.database_url or os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("未配置 DATABASE_URL，无法统计 tech_question.tags。")

    out_file = Path(args.out_file)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    candidates = asyncio.run(_run(database_url, args.scan_limit, args.top_n))
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scan_limit": args.scan_limit,
        "top_n": args.top_n,
        "candidates": candidates,
    }
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: wrote {len(candidates)} candidates to {out_file}")


if __name__ == "__main__":
    main()

