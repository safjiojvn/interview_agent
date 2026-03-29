"""题库检索：从 MySQL 题表加载技术/行为问题。"""

from __future__ import annotations

import asyncio
import json
import time
import re
from pathlib import Path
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
}

# 技术词库：只允许命中“已知技术词/短语”，避免把中文任意 2-6 字当关键词造成噪声。
# 说明：question_repository 的 SQL 使用 `LOWER(tags) LIKE %keyword%`，因此这里的 keyword
# 应尽量贴近数据库 `tech_question.tags` 的存储形式（中英混合都可）。
_MAX_TECH_KEYWORDS = 24

_TECH_KEYWORD_RULES: list[tuple[re.Pattern[str], str]] = [
    # 编程语言
    (re.compile(r"\bpython\b"), "python"),
    (re.compile(r"\bjava\b"), "java"),
    (re.compile(r"\bgo(lang)?\b"), "go"),
    (re.compile(r"\bc\+\+\b"), "c++"),
    (re.compile(r"\bc#\b"), "c#"),
    (re.compile(r"\bcsharp\b"), "c#"),
    (re.compile(r"\bnode\.?js\b"), "node.js"),
    (re.compile(r"\bnodejs\b"), "node.js"),
    (re.compile(r"\bjavascript\b"), "javascript"),
    (re.compile(r"\btypescript\b"), "typescript"),
    (re.compile(r"\brust\b"), "rust"),

    # 框架/工程
    (re.compile(r"\bspring\b"), "spring"),
    (re.compile(r"\bdjango\b"), "django"),
    (re.compile(r"\bflask\b"), "flask"),
    (re.compile(r"\bfastapi\b"), "fastapi"),

    # 数据库/中间件
    (re.compile(r"\bmysql\b"), "mysql"),
    (re.compile(r"\bpostgres(ql)?\b"), "postgresql"),
    (re.compile(r"\bpostgre(s)?\b"), "postgresql"),
    (re.compile(r"\bredis\b"), "redis"),
    (re.compile(r"\bmemcached\b"), "memcached"),
    (re.compile(r"\bmongodb\b"), "mongodb"),
    (re.compile(r"\bmongo(db)?\b"), "mongodb"),
    (re.compile(r"\bkafka\b"), "kafka"),
    (re.compile(r"\brabbitmq\b"), "rabbitmq"),
    (re.compile(r"\bactivemq\b"), "activemq"),
    (re.compile(r"\belasticsearch\b"), "elasticsearch"),
    (re.compile(r"\bclickhouse\b"), "clickhouse"),
    (re.compile(r"\bneo4j\b"), "neo4j"),

    # 计算/缓存/分布式
    (re.compile(r"\bmessage\s*queue\b"), "message queue"),
    (re.compile(r"\b消息队列\b"), "消息队列"),
    (re.compile(r"\b缓存\b"), "缓存"),
    (re.compile(r"\b分布式\b"), "分布式"),
    (re.compile(r"\b微服务\b"), "微服务"),
    (re.compile(r"\b一致性\b"), "一致性"),
    (re.compile(r"\b高可用\b"), "高可用"),
    (re.compile(r"\b负载均衡\b"), "负载均衡"),
    (re.compile(r"\b事务\b"), "事务"),
    (re.compile(r"\b隔离\b"), "隔离"),
    (re.compile(r"\b索引\b"), "索引"),

    # 并发/操作系统
    (re.compile(r"\b并发\b"), "并发"),
    (re.compile(r"\b线程\b"), "线程"),
    (re.compile(r"\b进程\b"), "进程"),
    (re.compile(r"\b锁\b"), "锁"),
    (re.compile(r"\b死锁\b"), "死锁"),

    # 网络/协议/安全
    (re.compile(r"\bhttp(s)?\b"), "http"),
    (re.compile(r"\bhttps\b"), "https"),
    (re.compile(r"\bgrpc\b"), "grpc"),
    (re.compile(r"\brest(\s*ful)?\b"), "rest"),
    (re.compile(r"\bgraphql\b"), "graphql"),
    (re.compile(r"\btcp\b"), "tcp"),
    (re.compile(r"\budp\b"), "udp"),
    (re.compile(r"\btls\b"), "tls"),
    (re.compile(r"\bjwt\b"), "jwt"),

    # 算法/数据结构
    (re.compile(r"\b算法\b"), "算法"),
    (re.compile(r"\b数据结构\b"), "数据结构"),
    (re.compile(r"\b时间复杂度\b"), "时间复杂度"),
    (re.compile(r"\b大\s*O\b"), "大O"),

    # 云原生/部署
    (re.compile(r"\bdocker\b"), "docker"),
    (re.compile(r"\bk8s\b|\bkubernetes\b"), "k8s"),
    (re.compile(r"\bhelm\b"), "helm"),
    (re.compile(r"\bnginx\b"), "nginx"),
    (re.compile(r"\bci/cd\b"), "ci/cd"),
    (re.compile(r"\bci\s*cd\b"), "ci/cd"),
    (re.compile(r"\b持续集成\b"), "持续集成"),
    (re.compile(r"\b持续交付\b"), "持续交付"),
]

_TECH_KEYWORD_SET = {kw for _, kw in _TECH_KEYWORD_RULES}

# 离线脚本生成的候选词缓存（避免运行时扫 `tech_question.tags` 全表）
_TECH_KEYWORD_CANDIDATES_CACHE_FILE = (
    Path(__file__).resolve().parents[2] / ".cache" / "tech_keyword_candidates.json"
)
_TECH_KEYWORD_CANDIDATES_CACHE_TTL_SEC = 3600  # 1 小时刷新一次
_TECH_KEYWORD_CANDIDATES_TOP_N = 160  # 从文件中最多取多少候选词参与匹配

_TECH_KEYWORD_CANDIDATES_CACHE: list[str] | None = None
_TECH_KEYWORD_CANDIDATES_CACHE_AT: float = 0.0


def _get_tech_keyword_candidates() -> list[str]:
    """从离线文件读取高频技术候选词，并做内存缓存。

    返回值用于 `_extract_tech_keywords()` 的“补齐候选关键词池”，提升匹配稳定性，
    避免每次请求都扫描 `tech_question.tags`。
    """
    global _TECH_KEYWORD_CANDIDATES_CACHE, _TECH_KEYWORD_CANDIDATES_CACHE_AT

    now = time.time()
    if (
        _TECH_KEYWORD_CANDIDATES_CACHE is not None
        and now - _TECH_KEYWORD_CANDIDATES_CACHE_AT < _TECH_KEYWORD_CANDIDATES_CACHE_TTL_SEC
    ):
        return _TECH_KEYWORD_CANDIDATES_CACHE

    p = _TECH_KEYWORD_CANDIDATES_CACHE_FILE
    try:
        if not p.exists():
            _TECH_KEYWORD_CANDIDATES_CACHE = []
            _TECH_KEYWORD_CANDIDATES_CACHE_AT = now
            return []

        # 如果文件很旧，也认为不再有效
        age_sec = now - p.stat().st_mtime
        if age_sec > _TECH_KEYWORD_CANDIDATES_CACHE_TTL_SEC:
            _TECH_KEYWORD_CANDIDATES_CACHE = []
            _TECH_KEYWORD_CANDIDATES_CACHE_AT = now
            return []

        data = json.loads(p.read_text(encoding="utf-8"))
        candidates = data.get("candidates")
        if not isinstance(candidates, list):
            _TECH_KEYWORD_CANDIDATES_CACHE = []
            _TECH_KEYWORD_CANDIDATES_CACHE_AT = now
            return []

        out: list[str] = []
        seen: set[str] = set()
        for cand in candidates:
            if not isinstance(cand, str):
                continue
            kw = cand.strip().lower()
            if len(kw) < 2 or kw in _KEYWORD_STOPWORDS:
                continue
            if kw in seen:
                continue
            seen.add(kw)
            out.append(kw)
            if len(out) >= _TECH_KEYWORD_CANDIDATES_TOP_N:
                break

        _TECH_KEYWORD_CANDIDATES_CACHE = out
        _TECH_KEYWORD_CANDIDATES_CACHE_AT = now
        return out
    except Exception:
        _TECH_KEYWORD_CANDIDATES_CACHE = []
        _TECH_KEYWORD_CANDIDATES_CACHE_AT = now
        return []


def _parse_mysql_url() -> dict[str, Any]:
    """把 `DATABASE_URL` 解析成 asyncmy 连接参数。"""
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
    """从 `jd + resume` 中提取技术关键词（用于命中 `tech_question.tags`）。"""
    resume_text = format_resume_for_prompt(resume)
    text = f"{jd}\n{resume_text}".lower()

    # 首选：仅命中“专业词库/规则”的 keyword（精确率优先）。
    out: list[str] = []
    seen: set[str] = set()
    for pat, kw in _TECH_KEYWORD_RULES:
        if kw in seen:
            continue
        if pat.search(text):
            out.append(kw)
            seen.add(kw)
            if len(out) >= _MAX_TECH_KEYWORDS:
                break

    # 增强：用 tech_question.tags 的分布频次构造候选词池，再做子串命中。
    # 这一步一般能覆盖规则里漏掉的领域词（例如某些你库里常见的中文短语）。
    if len(out) < _MAX_TECH_KEYWORDS:
        db_candidates = _get_tech_keyword_candidates()
        text_compact = text.replace(" ", "")
        for cand in db_candidates:
            if len(out) >= _MAX_TECH_KEYWORDS:
                break
            if cand in seen or len(cand) < 2:
                continue
            cand_compact = cand.replace(" ", "")
            if cand in text or (cand_compact and cand_compact in text_compact):
                out.append(cand)
                seen.add(cand)

    # 兜底：仅从候选 token 中挑“仍属于技术词库”的项，避免中文任意片段。
    if not out:
        candidates = re.findall(
            r"[a-z][a-z0-9+#\.-]{2,24}|[\u4e00-\u9fff]{2,6}",
            text,
        )
        for token in candidates:
            t = token.strip("._-")
            if len(t) < 2 or t in _KEYWORD_STOPWORDS:
                continue
            if t in _TECH_KEYWORD_SET and t not in seen:
                out.append(t)
                seen.add(t)
                if len(out) >= _MAX_TECH_KEYWORDS:
                    break

    return out


def extract_tech_stack_keywords(
    jd: str,
    resume: str | dict[str, Any],
    *,
    max_keywords: int | None = None,
) -> list[str]:
    """对外暴露：从 `jd + resume` 提取候选技术栈关键词列表。

    该函数主要用于“题库不足时”的兜底：让面试官基于技术栈自行出通用问题。
    """
    keywords = _extract_tech_keywords(jd, resume)
    if max_keywords is None:
        return keywords
    try:
        m = max(int(max_keywords), 1)
    except Exception:
        m = 1
    return keywords[:m]


async def _query_questions(sql: str, params: tuple[Any, ...]) -> list[str]:
    """执行 SQL 并返回第一列字符串结果（题干列表）。"""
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
    """在同步上下文中运行协程，兼容已有 event loop 的场景。"""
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
    extra_keywords: list[str] | None = None,
) -> list[str]:
    """检索技术题：优先用关键词命中 `tech_question.tags`，不足则随机补齐。

    practice 模式可将「薄弱技术关键词」置于 extra_keywords 前列，优先命中题库。
    """
    need = max(int(top_k), 1)
    keywords = _extract_tech_keywords(jd, resume)
    if extra_keywords:
        seen = set(keywords)
        for kw in extra_keywords:
            k = (kw or "").strip().lower()
            if k and k not in seen:
                keywords.insert(0, k)
                seen.add(k)
                if len(keywords) >= _MAX_TECH_KEYWORDS:
                    break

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
    focus_keywords: list[str] | None = None,
) -> list[str]:
    """检索行为/软实力题：从 `notech_question` 抽取；可选 focus_keywords 命中题干含关键字。"""
    del jd, resume
    need = max(int(top_k), 1)
    kws = [k.strip() for k in (focus_keywords or []) if k and len(k.strip()) >= 2][:6]
    if kws:
        where = " OR ".join(["question LIKE %s"] * len(kws))
        sql = (
            "SELECT question FROM notech_question "
            "WHERE question IS NOT NULL AND question <> '' "
            f"AND ({where}) "
            "ORDER BY RAND() LIMIT %s"
        )
        like_params = tuple(f"%{k}%" for k in kws)
        matched = await _query_questions(sql, like_params + (need,))
        if len(matched) >= need:
            return matched[:need]
        fill_count = need - len(matched)
        sql_fill = (
            "SELECT question FROM notech_question "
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
    extra_keywords: list[str] | None = None,
) -> list[str]:
    """同步包装：检索技术题。"""
    return _run_coro_sync(
        retrieve_technical_questions_async(
            jd, resume, top_k=top_k, extra_keywords=extra_keywords
        )
    )


def retrieve_behavioral_questions(
    jd: str,
    resume: str | dict[str, Any],
    *,
    top_k: int = 5,
    focus_keywords: list[str] | None = None,
) -> list[str]:
    """同步包装：检索行为/软实力题。"""
    return _run_coro_sync(
        retrieve_behavioral_questions_async(
            jd, resume, top_k=top_k, focus_keywords=focus_keywords
        )
    )
