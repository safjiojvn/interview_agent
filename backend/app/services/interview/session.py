"""Interview session state and next-question generation."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.services.llm.interviewer import format_resume_for_prompt, get_interview_agent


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


MAX_QUESTIONS = 20
_sessions: dict[str, InterviewSession] = {}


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


def generate_next_question(session_id: str, user_answer: str) -> tuple[str | None, bool, str | None]:
    session = get_session(session_id)
    if not session:
        raise ValueError(f"会话不存在: {session_id}")

    update_session_answer(session_id, user_answer)

    if len(session.qa_history) >= MAX_QUESTIONS:
        return (None, True, "本次面试问题已达上限，感谢您的参与。")

    agent = get_interview_agent()
    if agent is None:
        raise RuntimeError("Agent 未初始化，无法生成问题。请配置 DEEPSEEK_API_KEY 并确保 Agno 可正常加载。")

    resume_text = format_resume_for_prompt(session.resume)
    current_count = len(session.qa_history)
    remaining = MAX_QUESTIONS - current_count

    history_context: list[str] = []
    for i, qa in enumerate(session.qa_history, 1):
        history_context.append(f"问题{i}：{qa.question}")
        if qa.answer:
            history_context.append(f"回答{i}：{qa.answer}")
    history_text = "\n".join(history_context) if history_context else "（这是第一个问题）"

    END_MARKER = "【面试结束】"

    prompt = f"""你是一位专业的互联网行业求职面试官，正在进行一场面试。本场面试**最多** {MAX_QUESTIONS} 题，当前已问 {current_count} 题，剩余约 {remaining} 题。

【岗位描述】
{session.jd}

【候选人简历】
{resume_text}

【面试历史对话】
{history_text}

【评估维度说明】后续评估将按以下维度打分，提问时应有意识地覆盖这些维度，以便评估结果能反映候选人在各维度的表现。
- **技术五维度**：语言核心功底（如 C++/Java 等）、数据结构与算法、系统设计与架构、网络编程与并发、工程实践与工具链。
- **非技术五维度**：自我认知、学习能力、项目复盘能力、团队协作能力、抗压能力。

请根据以上信息，在以下两种输出中二选一：

**A. 继续提问**：若认为还需考察，请直接输出下一道问题（不要任何前缀或说明）。
**B. 结束面试**：若认为技术与非技术各维度、项目经历等已询问得差不多了，可以提前结束。此时请只输出一行：{END_MARKER}本次面试到此结束，感谢您的参与。（结束语可微调，但必须以 {END_MARKER} 开头）

要求（仅当继续提问时）：
1. 问题应围绕岗位描述、候选人简历（技术栈、项目经历、项目中涉及的技术等）展开，可追问上一问，也可问其他问题。
2. **注意对评估维度的覆盖**：在剩余题数内合理安排，兼顾技术五维度（语言核心、数据结构与算法、系统设计、网络与并发、工程实践与工具链）和非技术五维度（自我认知、学习能力、项目复盘能力、团队协作、抗压能力），避免某类维度遗漏或过度集中。
3. 避免重复主题，尽量覆盖简历中的主要项目与能力点。

请生成（下一道问题 或 以 {END_MARKER} 开头的结束语）："""

    response = agent.run(prompt)
    raw = (response.content or "").strip()

    if raw.startswith(END_MARKER):
        end_message = raw[len(END_MARKER) :].strip() or "本次面试到此结束，感谢您的参与。"
        return (None, True, end_message)

    session.add_qa(raw)
    return (raw, False, None)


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

