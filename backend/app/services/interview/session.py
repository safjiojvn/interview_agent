"""Interview session state and next-question generation."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.services.llm.interviewer import (
    format_resume_for_prompt,
    get_interview_agent,
    render_question_from_plan,
)
from app.services.interview.workflow import plan_next_question_with_workflow


@dataclass
class QAPair:
    question: str
    answer: str | None = None
    timestamp: datetime = field(default_factory=datetime.now)
    evaluation: dict[str, Any] | None = None


@dataclass
class InterviewSession:
    session_id: str
    jd: str
    resume: str | dict[str, Any]
    qa_history: list[QAPair] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def add_qa(self, question: str, answer: str | None = None):
        qa = QAPair(question=question, answer=answer)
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
    jd: str, resume: str | dict[str, Any], initial_question: str | None = None
) -> str:
    session_id = str(uuid.uuid4())
    session = InterviewSession(session_id=session_id, jd=jd, resume=resume)
    if initial_question:
        session.add_qa(initial_question)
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
    session_id: str, user_answer: str
) -> tuple[str | None, bool, str | None, bool]:
    session = get_session(session_id)
    if not session:
        raise ValueError(f"会话不存在: {session_id}")

    update_session_answer(session_id, user_answer)

    if len(session.qa_history) >= MAX_QUESTIONS:
        return (None, True, "本次面试问题已达上限，感谢您的参与。", False)

    agent = get_interview_agent()
    if agent is None:
        raise RuntimeError("Agent 未初始化，无法生成问题。请配置 DEEPSEEK_API_KEY 并确保 Agno 可正常加载。")

    resume_text = format_resume_for_prompt(session.resume)
    current_count = len(session.qa_history)
    remaining = MAX_QUESTIONS - current_count

    # 压缩历史对话，减少 token 与延迟
    history_text = _compact_history_text(session.qa_history)

    # 使用 Team + Workflow orchestration 生成下一题 question_plan + 感知结果
    wf_result = plan_next_question_with_workflow(
        jd=session.jd,
        resume=session.resume,
        history_text=history_text,
        current_count=current_count,
        remaining=remaining,
        perception_signals=None,
    )
    question_plan = wf_result.get("question_plan") or {}
    perception_struct = wf_result.get("perception") or {}
    chosen_domain = wf_result.get("chosen_domain") or "unknown"
    supervisor_reason = wf_result.get("supervisor_reason") or ""

    draft_question = question_plan.get("question_draft", "") or ""
    is_follow_up = bool(question_plan.get("is_follow_up", False))

    # 如果 Director 没能给出有效问题草稿，则简单退化为旧的“单 Agent”出题逻辑
    if not draft_question:
        prompt_fallback = f"""你是一位专业的互联网行业求职面试官，正在进行一场面试。本场面试**最多** {MAX_QUESTIONS} 题。
请根据岗位描述、候选人简历和历史问答，为候选人生成下一道合适的问题（不要输出结束语）：
【岗位描述】
{session.jd}
【候选人简历】
{resume_text}
【面试历史对话】
{history_text}"""
        resp_fb = agent.run(prompt_fallback)
        question_fb = (resp_fb.content or "").strip() if resp_fb.content else ""
        session.add_qa(question_fb)
        return (question_fb, False, None, False)

    # 主路径：由 Interviewer 将 question_plan 转成自然、流畅的问话
    question = render_question_from_plan(
        jd=session.jd,
        resume=session.resume,
        history_text=history_text,
        perception=perception_struct,
        chosen_domain=chosen_domain,
        supervisor_reason=supervisor_reason,
        question_plan=question_plan,
    )

    session.add_qa(question)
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

