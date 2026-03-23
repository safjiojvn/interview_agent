"""
技术/软实力题库 mock 检索；后续可替换为向量 RAG，保持函数签名即可。

题库需满足 orchestrator 中 top_k（技术至少 6、行为至少 5），并覆盖常见 JD/简历词，避免测试流程中空池或下标越界。
"""

from __future__ import annotations

import re
from typing import Any

from app.services.resume_text import format_resume_for_prompt

# 技术题：标签尽量覆盖「后端/Python/MySQL/Redis/算法/网络/项目」等常见测试简历用语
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
    (
        "RESTful API 设计中有哪些常见实践？如何设计分页与错误码？",
        ["接口", "api", "后端", "web", "服务"],
    ),
    (
        "Redis 常见数据结构有哪些？分别在什么场景下使用？",
        ["redis", "缓存", "后端", "存储"],
    ),
    (
        "简述 TCP 与 UDP 的区别，以及 HTTP/1.1 与 HTTP/2 的主要差异。",
        ["网络", "tcp", "udp", "http", "后端"],
    ),
    (
        "什么是索引？B+ 树索引大致如何工作？什么情况下索引会失效？",
        ["mysql", "数据库", "索引", "sql", "查询"],
    ),
    (
        "消息队列在系统解耦与削峰中如何发挥作用？你用过哪些中间件？",
        ["消息", "队列", "kafka", "rabbit", "异步"],
    ),
    (
        "如何实现接口幂等？在支付或下单场景中你会如何设计？",
        ["幂等", "订单", "支付", "接口", "后端"],
    ),
    (
        "简述微服务与单体应用的取舍，以及服务发现与配置中心的作用。",
        ["微服务", "分布式", "架构", "后端", "服务"],
    ),
    (
        "谈谈你对容器化（Docker）与 CI/CD 的理解，以及上线流程中的注意点。",
        ["docker", "ci", "cd", "部署", "工程"],
    ),
]

# 行为/软实力题：覆盖项目、压力、协作、学习、复盘等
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
    (
        "描述一次你主导或深度参与的项目：你的职责、关键决策与最终产出。",
        ["项目", "负责", "主导", "职责"],
    ),
    (
        "当需求频繁变更时，你如何与团队对齐优先级并保证交付？",
        ["需求", "变更", "优先级", "交付"],
    ),
    (
        "你如何向非技术同事解释技术风险或进度问题？请举例。",
        ["沟通", "风险", "非技术", "解释"],
    ),
    (
        "讲一次你从他人反馈中改进工作方式的经历。",
        ["反馈", "改进", "成长", "团队"],
    ),
    (
        "你如何平衡短期交付与长期代码质量？",
        ["质量", "交付", "权衡", "工程"],
    ),
    (
        "入职新公司或新技术栈时，你通常如何快速上手？",
        ["学习", "上手", "新技术", "适应"],
    ),
    (
        "描述一次跨组协作完成任务的经历：目标、分工与结果。",
        ["跨组", "协作", "分工", "目标"],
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


def _all_questions(bank: list[tuple[str, list[str]]]) -> list[str]:
    return [q for q, _ in bank]


def _ensure_count(ordered: list[str], bank_questions: list[str], need: int) -> list[str]:
    """保证返回恰好 need 条：先按排序结果去重追加，不足则按题库顺序循环补全（允许重复，避免越界）。"""
    seen: set[str] = set()
    out: list[str] = []
    for q in ordered:
        if q not in seen:
            seen.add(q)
            out.append(q)
        if len(out) >= need:
            return out[:need]
    if not bank_questions:
        return out[:need]
    i = 0
    while len(out) < need:
        out.append(bank_questions[i % len(bank_questions)])
        i += 1
    return out[:need]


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
    ordered = [q for _, q in ranked]
    merged = _ensure_count(ordered, _all_questions(_TECH_BANK), max(top_k, 1))
    return merged[:top_k]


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
    ordered = [q for _, q in ranked]
    merged = _ensure_count(ordered, _all_questions(_BEH_BANK), max(top_k, 1))
    return merged[:top_k]
