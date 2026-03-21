"""Interview session state and next-question generation."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.services.llm.interviewer import (
    format_resume_for_prompt,
    get_interview_agent,
    render_question_from_draft,
)
from app.services.interview.workflow import plan_next_question_with_workflow
from app.services.llm.director_behavioral import suggest_behavioral_direction
from app.services.llm.director_technical import suggest_technical_direction
from app.services.llm.model_provider import LLM_NOT_CONFIGURED_HINT


@dataclass
class QAPair:
    question: str
    answer: str | None = None
    timestamp: datetime = field(default_factory=datetime.now)
    evaluation: dict[str, Any] | None = None
    meta: dict[str, Any] | None = None


@dataclass
class InterviewSession:
    session_id: str
    jd: str
    resume: str | dict[str, Any]
    pressure_mode: str = "normal"
    last_question_plan: dict[str, Any] | None = None
    last_chosen_domain: str | None = None
    # 统计与深挖控制
    tech_streak: int = 0  # 连续技术题轮数
    has_technical: bool = False
    has_non_technical: bool = False
    qa_history: list[QAPair] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def add_qa(self, question: str, answer: str | None = None, meta: dict[str, Any] | None = None):
        qa = QAPair(question=question, answer=answer, meta=meta)
        self.qa_history.append(qa)
        self.updated_at = datetime.now()

    def update_qa_evaluation(self, index: int, evaluation: dict[str, Any]):
        if 0 <= index < len(self.qa_history):
            self.qa_history[index].evaluation = evaluation
            self.updated_at = datetime.now()

    def get_last_question(self) -> str | None:
        return self.qa_history[-1].question if self.qa_history else None

    def get_last_answer(self) -> str | None:
        return self.qa_history[-1].answer if self.qa_history else None


MAX_QUESTIONS = 5
MAX_TECH_FOLLOW_STREAK = 2  # 最多连续按 depth_plan 深挖的技术题轮数
MAX_BEHAVIOR_FOLLOW_STREAK = 2  # 最多连续按 star_plan 深挖的行为面题轮数
_sessions: dict[str, InterviewSession] = {}


def _compact_history_text(
    qa_history: list[QAPair],
    *,
    keep_last_pairs: int = 4,
    answer_char_limit: int = 400,
    question_char_limit: int = 200,
    topic_max: int = 8,
) -> str:
    """
    Compress history to reduce tokens for LLM calls:
    - Keep the last N QA pairs (full text but truncated per field)
    - Summarize earlier questions as a topic list
    """
    if not qa_history:
        return "（这是第一个问题）"

    def _clip(s: str, n: int) -> str:
        s = (s or "").strip()
        return s if len(s) <= n else s[:n] + "…"

    total = len(qa_history)
    head_count = max(0, total - keep_last_pairs)

    lines: list[str] = []
    if head_count > 0:
        topics = [_clip(qa.question, 60) for qa in qa_history[:head_count]]
        topics = [t for t in topics if t]
        topics = topics[-topic_max:]
        topic_text = "；".join(topics) if topics else "（无）"
        lines.append(f"【早期对话摘要】此前共 {head_count} 题，主题概览：{topic_text}")

    tail = qa_history[head_count:]
    start_idx = head_count + 1
    for i, qa in enumerate(tail, start_idx):
        q = _clip(qa.question, question_char_limit)
        a = _clip(qa.answer or "", answer_char_limit) if qa.answer else ""
        lines.append(f"问题{i}：{q}")
        if a:
            lines.append(f"回答{i}：{a}")

    return "\n".join(lines).strip()


def create_interview_session(
    jd: str,
    resume: str | dict[str, Any],
    initial_question: str | None = None,
    pressure_mode: str | None = None,
) -> str:
    session_id = str(uuid.uuid4())
    mode = (pressure_mode or "normal").lower().strip()
    if mode not in {"gentle", "normal", "stress"}:
        mode = "normal"
    session = InterviewSession(
        session_id=session_id,
        jd=jd,
        resume=resume,
        pressure_mode=mode,
    )
    if initial_question:
        # 开场问题暂不带详细 plan 元信息，仅标记为 opening
        session.add_qa(initial_question, meta={"domain": "opening"})
    _sessions[session_id] = session
    return session_id


def get_session(session_id: str) -> InterviewSession | None:
    return _sessions.get(session_id)


def update_session_answer(session_id: str, answer: str) -> bool:
    session = _sessions.get(session_id)
    if not session or not session.qa_history:
        return False
    session.qa_history[-1].answer = answer
    session.updated_at = datetime.now()
    return True


def generate_next_question(
    session_id: str,
    user_answer: str,
) -> tuple[str | None, bool, str | None, bool]:
    session = get_session(session_id)
    if not session:
        raise ValueError(f"会话不存在: {session_id}")

    update_session_answer(session_id, user_answer)

    if len(session.qa_history) >= MAX_QUESTIONS:
        return (None, True, "本次面试问题已达上限，感谢您的参与。", False)

    agent = get_interview_agent()
    if agent is None:
        raise RuntimeError(f"Agent 未初始化，无法生成问题。{LLM_NOT_CONFIGURED_HINT}")

    resume_text = format_resume_for_prompt(session.resume)
    current_count = len(session.qa_history)
    remaining = MAX_QUESTIONS - current_count

    # 压缩历史对话，减少 token 与延迟
    history_text = _compact_history_text(session.qa_history)

    # 若上一轮为技术题且给出了 depth_plan，本轮“可选地”按该 depth_plan 继续由技术 Director 深挖
    force_tech_follow = False
    depth_hint: str | None = None
    # 若上一轮为行为面题且给出了 star_plan，本轮“可选地”按该 star_plan 继续由行为面 Director 深挖
    force_behavior_follow = False
    star_hint: str | None = None

    if isinstance(session.last_question_plan, dict):
        if session.last_chosen_domain == "technical":
            depth_list = session.last_question_plan.get("depth_plan") or []
            # 仅在以下条件下才继续技术深挖：
            # 1）有明确的 depth_plan；
            # 2）当前连续技术题轮数未超过上限；
            # 3）在剩余题数不多且还没考察非技术时，不再强制技术深挖，给非技术留出空间。
            if isinstance(depth_list, list) and depth_list:
                if (
                    session.tech_streak < MAX_TECH_FOLLOW_STREAK
                    and not (remaining <= 2 and not session.has_non_technical)
                ):
                    depth_hint = str(depth_list[0])
                    force_tech_follow = True
        elif session.last_chosen_domain == "non_technical":
            star_list = session.last_question_plan.get("star_plan") or []
            # 行为面深挖控制：
            # 1）有明确的 star_plan；
            # 2）当前连续非技术题轮数未超过上限（复用 tech_streak 逻辑不合适，未来可按需拆分）；
            # 3）在剩余题数不多且还没考察技术时，不再强制行为面深挖，给技术题留出空间。
            if isinstance(star_list, list) and star_list:
                non_tech_streak = session.tech_streak if False else 0  # 占位，下面按 domain 更新覆盖
                if not (remaining <= 2 and not session.has_technical):
                    star_hint = str(star_list[0])
                    force_behavior_follow = True

    if force_tech_follow:
        question_plan = (
            suggest_technical_direction(
                jd=session.jd,
                resume=session.resume,
                history_text=history_text,
                current_count=current_count,
                remaining=remaining,
                depth_hint=depth_hint,
            )
            or {}
        )
        # 按 depth_plan 明确属于对上一题的追问
        question_plan["is_follow_up"] = True
        chosen_domain = "technical"
        supervisor_reason = "上一轮技术问题给出了深挖计划，本轮按照该计划继续由技术面试官追问。"
    elif force_behavior_follow:
        question_plan = (
            suggest_behavioral_direction(
                jd=session.jd,
                resume=session.resume,
                history_text=history_text,
                current_count=current_count,
                remaining=remaining,
                star_hint=star_hint,
            )
            or {}
        )
        # 按 STAR 计划明确属于对上一题的追问
        question_plan["is_follow_up"] = True
        chosen_domain = "non_technical"
        supervisor_reason = "上一轮行为面问题给出了 STAR 深挖计划，本轮按照该计划继续由行为面试官追问。"
    else:
        # 默认路径：使用 Team + Workflow orchestration 生成下一题 question_plan
        wf_result = plan_next_question_with_workflow(
            jd=session.jd,
            resume=session.resume,
            history_text=history_text,
            current_count=current_count,
            remaining=remaining,
        )
        question_plan = wf_result.get("question_plan") or {}
        chosen_domain = wf_result.get("chosen_domain") or "unknown"
        supervisor_reason = wf_result.get("supervisor_reason") or ""

    # 记录本轮 plan 与领域，供下一轮决定是否继续按 depth_plan 深挖，
    # 同时更新技术/非技术覆盖与连续技术题统计
    session.last_question_plan = question_plan
    session.last_chosen_domain = chosen_domain
    if chosen_domain == "technical":
        session.tech_streak += 1
        session.has_technical = True
    elif chosen_domain == "non_technical":
        session.tech_streak = 0
        session.has_non_technical = True

    draft_question = question_plan.get("question_draft", "") or ""
    is_follow_up = bool(question_plan.get("is_follow_up", False))

    # 强制要求 Director 必须给出有效 question_draft（Director 内部已有规则兜底）
    if not draft_question:
        raise RuntimeError("Director 未能生成有效 question_draft，请检查 Director prompt/解析逻辑。")

    # 渲染仅依赖 Director 的问题草稿，语气由会话级压力模式控制
    question = render_question_from_draft(draft_question, pressure_mode=session.pressure_mode)

    # 将本轮问题的关键信息一并写入 meta，供评估阶段使用
    qa_meta: dict[str, Any] = {
        "domain": chosen_domain,
        "question_plan_reason": question_plan.get("reason", ""),
        "target_capabilities": question_plan.get("target_capabilities") or [],
        "depth_plan": question_plan.get("depth_plan") or [],
        "star_plan": question_plan.get("star_plan") or [],
        "is_follow_up": is_follow_up,
        "is_final_question": bool(question_plan.get("is_final_question", False)),
    }
    session.add_qa(question, meta=qa_meta)
    return (question, False, None, is_follow_up)


def get_session_summary(session_id: str) -> dict[str, Any]:
    session = get_session(session_id)
    if not session:
        return {}

    return {
        "session_id": session.session_id,
        "jd": session.jd,
        "question_count": len(session.qa_history),
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat(),
        "qa_history": [
            {
                "question": qa.question,
                "answer": qa.answer,
                "timestamp": qa.timestamp.isoformat(),
                "evaluation": qa.evaluation,
            }
            for qa in session.qa_history
        ],
    }

