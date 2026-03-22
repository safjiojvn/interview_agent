"""
技术/软实力题库 mock 检索；后续可替换为向量 RAG，保持函数签名即可。
"""

from __future__ import annotations

import re
from typing import Any

from app.services.resume_text import format_resume_for_prompt

_TECH_BANK: list[tuple[str, list[str]]] = [
    (
        "请解释进程与线程的区别，以及在什么场景下你会优先选择多进程或多线程？",
        ["并发", "操作系统", "线程", "进程", "后端", "java", "go"],
    ),
    (
        "简述 HTTP 与 HTTPS 的主要区别，TLS 握手大致包含哪些步骤？",
        ["网络", "http", "https", "安全", "后端"],
    ),
    (
        "给定一个无序数组，如何在 O(n) 时间复杂度内找出第 k 大的元素？思路即可。",
        ["算法", "数据结构", "数组", "排序", "堆"],
    ),
    (
        "如何设计一个短链接服务？请从存储、路由、扩容与一致性几方面简述。",
        ["系统设计", "分布式", "缓存", "redis", "mysql"],
    ),
    (
        "谈谈你对事务隔离级别的理解，以及在实际项目中如何避免脏读与幻读？",
        ["数据库", "mysql", "事务", "隔离", "sql"],
    ),
    (
        "在 Python/Java 中如何实现一个线程安全的单例？需要注意哪些问题？",
        ["语言", "python", "java", "并发", "单例"],
    ),
]

_BEH_BANK: list[tuple[str, list[str]]] = [
    (
        "请描述一次你在团队中与他人意见不一致的经历，你是如何沟通并推进事情的？",
        ["协作", "沟通", "团队", "冲突"],
    ),
    (
        "讲一个你在高压截止期限下交付项目的例子：当时的目标、你的行动与结果。",
        ["压力", "deadline", "项目", "交付"],
    ),
    (
        "你最近主动学习的一项新技能或新技术是什么？你是规划学习路径并验证效果的？",
        ["学习", "成长", "自学", "技术"],
    ),
    (
        "分享一次失败或挫折经历：你如何看待它，事后有哪些复盘与改进？",
        ["复盘", "失败", "反思", "改进"],
    ),
    (
        "在多角色协作（产品、设计、测试等）中，你如何确保目标对齐与信息同步？",
        ["协作", "跨部门", "目标", "沟通"],
    ),
]


def _tokenize(text: str) -> set[str]:
    t = text.lower()
    parts = re.split(r"[^\w\u4e00-\u9fff]+", t)
    return {p for p in parts if len(p) >= 2}


def _score_item(blob: str, tags: list[str], jd_resume_tokens: set[str]) -> float:
    score = 0.0
    for tag in tags:
        if tag.lower() in blob.lower():
            score += 2.0
        if tag in jd_resume_tokens:
            score += 1.5
    return score


def retrieve_technical_questions(
    jd: str,
    resume: str | dict[str, Any],
    *,
    top_k: int = 6,
) -> list[str]:
    resume_text = format_resume_for_prompt(resume)
    blob = f"{jd}\n{resume_text}"
    tokens = _tokenize(blob)
    ranked: list[tuple[float, str]] = []
    for q, tags in _TECH_BANK:
        s = _score_item(blob, tags, tokens)
        ranked.append((s, q))
    ranked.sort(key=lambda x: x[0], reverse=True)
    out = [q for _, q in ranked[:top_k]]
    if len(out) < top_k:
        for q, _ in _TECH_BANK:
            if q not in out:
                out.append(q)
            if len(out) >= top_k:
                break
    return out[:top_k]


def retrieve_behavioral_questions(
    jd: str,
    resume: str | dict[str, Any],
    *,
    top_k: int = 5,
) -> list[str]:
    resume_text = format_resume_for_prompt(resume)
    blob = f"{jd}\n{resume_text}"
    tokens = _tokenize(blob)
    ranked: list[tuple[float, str]] = []
    for q, tags in _BEH_BANK:
        s = _score_item(blob, tags, tokens)
        ranked.append((s, q))
    ranked.sort(key=lambda x: x[0], reverse=True)
    out = [q for _, q in ranked[:top_k]]
    if len(out) < top_k:
        for q, _ in _BEH_BANK:
            if q not in out:
                out.append(q)
            if len(out) >= top_k:
                break
    return out[:top_k]
