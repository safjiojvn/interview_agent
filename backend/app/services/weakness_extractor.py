"""从单题 async_evaluation 聚合面试薄弱维度，供练习模式选题与画像更新。"""

from __future__ import annotations

from typing import Any

from app.services.evaluator import NON_TECHNICAL_DIMS, TECHNICAL_DIMS

# 技术维度 -> MySQL 题库 tags 侧向关键词（与 question_repository 风格一致）
_TECH_DIM_KEYWORDS: dict[str, list[str]] = {
    "language_core": ["python", "java", "编程语言", "语法"],
    "data_structure_algorithm": ["算法", "数据结构", "leetcode"],
    "system_design": ["系统设计", "微服务", "分布式", "架构"],
    "network_concurrency": ["并发", "网络", "tcp", "线程"],
    "engineering_tools": ["git", "docker", "工程", "测试"],
}

# 非技术维度 -> 中文侧重（行为题检索 / prompt 补充）
_BEH_DIM_LABELS: dict[str, str] = {
    "self_awareness": "自我认知与表达",
    "learning_ability": "学习与复盘",
    "project_retrospective": "项目复盘",
    "teamwork": "团队协作",
    "stress_resistance": "抗压与沟通",
}


def _clip_dim(v: Any) -> float | None:
    try:
        x = float(v)
        return max(0.0, min(10.0, x))
    except (TypeError, ValueError):
        return None


def _collect_evaluations(qa_history: list[Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for qa in qa_history:
        meta = qa.meta or {}
        segs = meta.get("segments")
        if isinstance(segs, list) and segs:
            for seg in segs:
                ev = seg.get("async_evaluation")
                if isinstance(ev, dict):
                    out.append(ev)
        elif qa.async_evaluation and isinstance(qa.async_evaluation, dict):
            out.append(qa.async_evaluation)
    return out


def extract_weak_points_from_session(qa_history: list[Any]) -> dict[str, Any]:
    """聚合维度分：低于 6/10 的记为薄弱；并收集技术关键词用于 RAG。"""
    tech_scores: dict[str, list[float]] = {k: [] for k in TECHNICAL_DIMS}
    beh_scores: dict[str, list[float]] = {k: [] for k in NON_TECHNICAL_DIMS}

    for ev in _collect_evaluations(qa_history):
        ds = ev.get("dimension_scores")
        if not isinstance(ds, dict):
            continue
        for k, v in ds.items():
            fv = _clip_dim(v)
            if fv is None:
                continue
            if k in tech_scores:
                tech_scores[k].append(fv)
            elif k in beh_scores:
                beh_scores[k].append(fv)

    weak_tech_keywords: list[str] = []
    for dim, scores in tech_scores.items():
        if not scores:
            continue
        avg = sum(scores) / len(scores)
        if avg < 6.0:
            for kw in _TECH_DIM_KEYWORDS.get(dim, [dim]):
                if kw not in weak_tech_keywords:
                    weak_tech_keywords.append(kw)

    weak_beh: list[str] = []
    for dim, scores in beh_scores.items():
        if not scores:
            continue
        avg = sum(scores) / len(scores)
        if avg < 6.0:
            label = _BEH_DIM_LABELS.get(dim, dim)
            if label not in weak_beh:
                weak_beh.append(label)

    notes_parts: list[str] = []
    if weak_tech_keywords:
        notes_parts.append("技术侧重补强：" + "、".join(weak_tech_keywords[:8]))
    if weak_beh:
        notes_parts.append("软实力侧重：" + "、".join(weak_beh[:6]))

    return {
        "technical_keywords": weak_tech_keywords[:16],
        "behavioral_focus": weak_beh[:10],
        "notes": "；".join(notes_parts) if notes_parts else "",
        "dimension_avgs": {
            "technical": {k: round(sum(v) / len(v), 2) for k, v in tech_scores.items() if v},
            "non_technical": {k: round(sum(v) / len(v), 2) for k, v in beh_scores.items() if v},
        },
    }
