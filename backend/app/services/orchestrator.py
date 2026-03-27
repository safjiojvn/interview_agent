"""面试会话编排：先技术面试官，后非技术面试官；含 RAG 与深挖阶段。"""

from __future__ import annotations

import asyncio
import time
import uuid   #生成唯一会话ID
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable

from app.services.answer_evaluator import evaluate_single_answer_sync #评估答案质量
from app.services.behavioral_agent import (
    generate_scenario_question,  #生成情景题
    polish_rag_question as beh_polish_rag, #润色RAG问题
    transition_from_technical,  #技术面试过渡语
)
from app.services.llm_provider import LLM_NOT_CONFIGURED_HINT #LLM未配置时的提示信息
from app.services.question_repository import (
    extract_tech_stack_keywords,
    retrieve_behavioral_questions,
    retrieve_technical_questions,
)
from app.services.persistence import load_session, save_session
from app.services.question_sanitize import normalize_question_text, strip_leading_greeting
from app.services.technical_agent import (
    SELF_INTRO_PROMPT,
    generate_project_grilling_question,  # 生成项目追问
    opening_message,  # 开场白
    generate_tech_stack_question,  # 题库不足兜底题
    polish_rag_question as tech_polish_rag,  # 润色RAG问题
)
#问题数量设置
TECH_RAG_COUNT = 1       # 技术RAG问题数量
TECH_PROJECT_ROUNDS = 1  # 技术深挖轮数
BEH_RAG_COUNT = 1       # 行为RAG问题数量
BEH_STORY_ROUNDS = 1    # 行为情景轮数

#面试阶段枚举
class InterviewPhase(str, Enum):
    SELF_INTRO = "self_intro"
    TECH_RAG = "technical_rag"
    TECH_PROJECT = "technical_project"
    BEH_RAG = "behavioral_rag"
    BEH_STORY = "behavioral_story"
    COMPLETED = "completed"

#问题对类，包含问题、答案、时间戳、异步评估和元数据
@dataclass
class QAPair:
    question: str
    answer: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    async_evaluation: dict[str, Any] | None = None 
    meta: dict[str, Any] | None = None #存储面试官类型、阶段等额外信息


@dataclass
class InterviewSession:
    session_id: str #会话唯一标识
    jd: str
    resume: str | dict[str, Any]
    resume_url: str | None = None #简历文件URL
    pressure_mode: str = "normal"
    phase: InterviewPhase = InterviewPhase.SELF_INTRO
    tech_rag_pool: list[str] = field(default_factory=list)
    beh_rag_pool: list[str] = field(default_factory=list)
    tech_rag_asked: int = 0 #已问技术RAG问题数
    tech_project_round: int = 0 #技术项目深挖轮数
    beh_rag_asked: int = 0 #已问行为RAG问题数
    beh_story_round: int = 0 #行为情景故事轮数
    qa_history: list[QAPair] = field(default_factory=list) #问答历史记录
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    #添加新问题到历史记录，并更新时间戳。
    def add_qa(self, question: str, meta: dict[str, Any] | None = None) -> None:
        m = meta or {}
        q = normalize_question_text(question)
        kind = str(m.get("kind", ""))
        if kind in ("behavioral_rag", "behavioral_story"):
            q = strip_leading_greeting(q)
        self.qa_history.append(QAPair(question=q, meta=m))
        self.updated_at = datetime.now()
        _persist_session(self)
    #更新最后一个问题的答案。
    def update_last_answer(self, answer: str) -> None:
        if self.qa_history:
            self.qa_history[-1].answer = answer
            self.updated_at = datetime.now()
            _persist_session(self)

#内存存储所有面试会话，使用session_id作为键。 
_sessions: dict[str, InterviewSession] = {}


def _serialize_session(session: InterviewSession) -> dict[str, Any]:
    return {
        "session_id": session.session_id,
        "jd": session.jd,
        "resume": session.resume,
        "resume_url": session.resume_url,
        "pressure_mode": session.pressure_mode,
        "phase": session.phase.value,
        "tech_rag_pool": session.tech_rag_pool,
        "beh_rag_pool": session.beh_rag_pool,
        "tech_rag_asked": session.tech_rag_asked,
        "tech_project_round": session.tech_project_round,
        "beh_rag_asked": session.beh_rag_asked,
        "beh_story_round": session.beh_story_round,
        "qa_history": [
            {
                "question": qa.question,
                "answer": qa.answer,
                "timestamp": qa.timestamp.isoformat(),
                "async_evaluation": qa.async_evaluation,
                "meta": qa.meta,
            }
            for qa in session.qa_history
        ],
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat(),
    }


def _deserialize_session(data: dict[str, Any]) -> InterviewSession:
    qa_history: list[QAPair] = []
    for item in data.get("qa_history") or []:
        ts_raw = item.get("timestamp")
        try:
            ts = datetime.fromisoformat(ts_raw) if ts_raw else datetime.now()
        except Exception:
            ts = datetime.now()
        qa_history.append(
            QAPair(
                question=str(item.get("question") or ""),
                answer=str(item.get("answer") or ""),
                timestamp=ts,
                async_evaluation=item.get("async_evaluation"),
                meta=item.get("meta") or None,
            )
        )
    created_raw = data.get("created_at")
    updated_raw = data.get("updated_at")
    try:
        created_at = datetime.fromisoformat(created_raw) if created_raw else datetime.now()
    except Exception:
        created_at = datetime.now()
    try:
        updated_at = datetime.fromisoformat(updated_raw) if updated_raw else datetime.now()
    except Exception:
        updated_at = datetime.now()
    phase_raw = str(data.get("phase") or InterviewPhase.SELF_INTRO.value)
    try:
        phase = InterviewPhase(phase_raw)
    except Exception:
        phase = InterviewPhase.SELF_INTRO
    return InterviewSession(
        session_id=str(data.get("session_id") or ""),
        jd=str(data.get("jd") or ""),
        resume=data.get("resume") or "",
        resume_url=data.get("resume_url"),
        pressure_mode=str(data.get("pressure_mode") or "normal"),
        phase=phase,
        tech_rag_pool=list(data.get("tech_rag_pool") or []),
        beh_rag_pool=list(data.get("beh_rag_pool") or []),
        tech_rag_asked=int(data.get("tech_rag_asked") or 0),
        tech_project_round=int(data.get("tech_project_round") or 0),
        beh_rag_asked=int(data.get("beh_rag_asked") or 0),
        beh_story_round=int(data.get("beh_story_round") or 0),
        qa_history=qa_history,
        created_at=created_at,
        updated_at=updated_at,
    )


def _persist_session(session: InterviewSession) -> None:
    try:
        save_session(session.session_id, _serialize_session(session))
    except Exception:
        pass


def _last_question(session: InterviewSession) -> str:
    return session.qa_history[-1].question if session.qa_history else ""

#压缩历史对话
def _compact_history(session: InterviewSession, max_chars: int = 8000) -> str:
    lines: list[str] = []
    for i, qa in enumerate(session.qa_history, 1):
        q = (qa.question or "").strip()
        a = (qa.answer or "").strip()
        lines.append(f"Q{i}: {q}")
        if a:
            lines.append(f"A{i}: {a[:2000]}")
    text = "\n".join(lines)
    return text if len(text) <= max_chars else text[-max_chars:]

#根据ID获取会话对象
def get_session(session_id: str) -> InterviewSession | None:
    sess = _sessions.get(session_id)
    if sess:
        return sess
    data = load_session(session_id)
    if not data:
        return None
    restored = _deserialize_session(data)
    if restored.session_id:
        _sessions[session_id] = restored
        return restored
    return None

#调度异步评估任务
def _schedule_async_eval(
    session_id: str,
    qa_index: int,
    bg: Callable[..., Any] | None,
) -> None:
    if bg is None:
        return

    def _job() -> None:
        sess = _sessions.get(session_id)
        if not sess or qa_index < 0 or qa_index >= len(sess.qa_history):
            return
        qa = sess.qa_history[qa_index]
        meta = qa.meta or {}
        try:
            ev = evaluate_single_answer_sync(
                question=qa.question,
                answer=qa.answer or "",
                jd=sess.jd,
                resume=sess.resume,
                agent_label=str(meta.get("agent", "")),
                phase=str(meta.get("phase", "")),
            )
            qa.async_evaluation = ev
        except Exception as e:
            qa.async_evaluation = {"error": str(e), "suggestions": ""}
        sess.updated_at = datetime.now()
        _persist_session(sess)

    try:
        bg(_job)
    except Exception:
        _job()

#创建新会话
def create_session(
    *,
    jd: str,
    resume: str | dict[str, Any],
    resume_url: str | None,
    pressure_mode: str | None,
    background_add_task: Callable[..., Any] | None = None,
) -> tuple[str, str]:
    sid = str(uuid.uuid4())
    mode = (pressure_mode or "normal").lower().strip()
    if mode not in {"gentle", "normal", "stress"}:
        mode = "normal"

    tech_pool = retrieve_technical_questions(jd, resume, top_k=max(TECH_RAG_COUNT + 2, 6))
    beh_pool = retrieve_behavioral_questions(jd, resume, top_k=max(BEH_RAG_COUNT + 2, 5))

    session = InterviewSession(
        session_id=sid,
        jd=jd,
        resume=resume,
        resume_url=resume_url,
        pressure_mode=mode,
        phase=InterviewPhase.SELF_INTRO,
        tech_rag_pool=tech_pool,
        beh_rag_pool=beh_pool,
    )
    _sessions[sid] = session

    # 如果技术题库不足（甚至为空），后续在技术 RAG 阶段会用技术栈兜底生成通用题目。

    opener = opening_message(jd, resume, pressure_mode=mode)
    combined = f"{opener.rstrip()}{SELF_INTRO_PROMPT}".strip()

    session.add_qa(
        combined,
        meta={
            "phase": InterviewPhase.SELF_INTRO.value,
            "agent": "技术面试官",
            "kind": "self_intro",
        },
    )
    session.tech_rag_asked = 0
    return sid, _last_question(session)


def submit_answer_and_next_question(
    session_id: str,
    user_answer: str,
    background_add_task: Callable[..., Any] | None = None,
) -> tuple[str | None, bool, str | None, dict[str, Any]]:
    session = get_session(session_id)
    if not session:
        raise ValueError(f"会话不存在: {session_id}")
    if not session.qa_history:
        raise ValueError("会话状态异常：无问题记录")
    #更新最后一个问题的答案，记录索引用于异步评估。
    session.update_last_answer(user_answer)
    qa_index = len(session.qa_history) - 1

    #包装后台任务执行器，调度异步评估。
    def _bg_wrapper(fn: Callable[[], None]) -> None:
        if background_add_task:
            try:
                background_add_task(fn)
                return
            except Exception:
                pass
        fn()

    _schedule_async_eval(session_id, qa_index, _bg_wrapper)

    def _response_meta() -> dict[str, Any]:
        """必须与当前 session.phase 一致（本函数内会多次改 phase，勿在开头缓存 phase）。"""
        return {"phase": session.phase.value}

    # 已答完自我介绍，进入技术 RAG 第一题
    if session.phase == InterviewPhase.SELF_INTRO:
        session.phase = InterviewPhase.TECH_RAG
        idx = 0
        if idx < len(session.tech_rag_pool):
            base = session.tech_rag_pool[idx]
            q = tech_polish_rag(
                session.jd,
                session.resume,
                base,
                index_one_based=idx + 1,
                pressure_mode=session.pressure_mode,
            )
        else:
            # 技术题库抽取不足：使用技术栈生成兜底通用题目
            tech_keywords = extract_tech_stack_keywords(session.jd, session.resume)
            q = generate_tech_stack_question(
                session.jd,
                session.resume,
                tech_keywords,
                index_one_based=idx + 1,
                pressure_mode=session.pressure_mode,
            )
        session.add_qa(
            q,
            meta={
                "phase": InterviewPhase.TECH_RAG.value,
                "agent": "技术面试官",
                "kind": "tech_rag",
                "rag_index": idx,
            },
        )
        session.tech_rag_asked = 1

        return _last_question(session), False, None, _response_meta()

	#技术RAG阶段：如果未达到数量要求，从池中取下一个问题。

    if session.phase == InterviewPhase.TECH_RAG:
        if session.tech_rag_asked < TECH_RAG_COUNT:
            idx = session.tech_rag_asked
            if idx < len(session.tech_rag_pool):
                base = session.tech_rag_pool[idx]
                q = tech_polish_rag(
                    session.jd,
                    session.resume,
                    base,
                    index_one_based=idx + 1,
                    pressure_mode=session.pressure_mode,
                )
            else:
                # 题库不足：补齐通用技术题
                tech_keywords = extract_tech_stack_keywords(session.jd, session.resume)
                q = generate_tech_stack_question(
                    session.jd,
                    session.resume,
                    tech_keywords,
                    index_one_based=idx + 1,
                    pressure_mode=session.pressure_mode,
                )
            session.add_qa(
                q,
                meta={
                    "phase": InterviewPhase.TECH_RAG.value,
                    "agent": "技术面试官",
                    "kind": "tech_rag",
                    "rag_index": idx,
                },
            )
            session.tech_rag_asked += 1

            return _last_question(session), False, None, _response_meta()
        # RAG阶段完成，切换到项目深挖阶段
        session.phase = InterviewPhase.TECH_PROJECT
        session.tech_project_round = 1
        hist = _compact_history(session)
        q, tech_fu = generate_project_grilling_question(
            session.jd,
            session.resume,
            hist,
            round_one_based=session.tech_project_round,
            pressure_mode=session.pressure_mode,
        )
        if not q.strip():
            raise RuntimeError(f"无法生成项目深挖问题。{LLM_NOT_CONFIGURED_HINT}")
        session.add_qa(
            q,
            meta={
                "phase": InterviewPhase.TECH_PROJECT.value,
                "agent": "技术面试官",
                "kind": "tech_project",
                "round": session.tech_project_round,
                "is_follow_up": bool(tech_fu),
            },
        )
        return _last_question(session), False, None, _response_meta()
	#项目深挖阶段：如果未达到轮数要求，生成下一轮追问。
    if session.phase == InterviewPhase.TECH_PROJECT:
        if session.tech_project_round < TECH_PROJECT_ROUNDS:
            session.tech_project_round += 1
            hist = _compact_history(session)
            q, tech_fu = generate_project_grilling_question(
                session.jd,
                session.resume,
                hist,
                round_one_based=session.tech_project_round,
                pressure_mode=session.pressure_mode,
            )
            if not q.strip():
                raise RuntimeError(f"无法生成项目深挖问题。{LLM_NOT_CONFIGURED_HINT}")
            session.add_qa(
                q,
                meta={
                    "phase": InterviewPhase.TECH_PROJECT.value,
                    "agent": "技术面试官",
                    "kind": "tech_project",
                    "round": session.tech_project_round,
                    "is_follow_up": bool(tech_fu),
                },
            )
            return _last_question(session), False, None, _response_meta()
        # # 技术面试完成，切换到行为面试
        session.phase = InterviewPhase.BEH_RAG
        session.beh_rag_asked = 0
        trans = transition_from_technical(session.jd, session.resume, pressure_mode=session.pressure_mode)
        trans = strip_leading_greeting(normalize_question_text(trans))
        if not session.beh_rag_pool:
			# 无行为RAG题库，直接进入情景故事
            session.phase = InterviewPhase.BEH_STORY
            session.beh_story_round = 1
            hist = _compact_history(session)
            q = generate_scenario_question(
                session.jd,
                session.resume,
                hist,
                round_one_based=session.beh_story_round,
                pressure_mode=session.pressure_mode,
            )
            q = strip_leading_greeting(normalize_question_text(q))
            combined = f"{trans.rstrip()}{q}".strip()
            session.add_qa(
                combined,
                meta={
                    "phase": InterviewPhase.BEH_STORY.value,
                    "agent": "非技术面试官",
                    "kind": "behavioral_story",
                    "round": session.beh_story_round,
                },
            )
            return _last_question(session), False, None, _response_meta()
        # 有行为RAG题库，先问RAG问题
        first_b = session.beh_rag_pool[0]
        q_beh = beh_polish_rag(
            session.jd,
            session.resume,
            first_b,
            index_one_based=1,
            pressure_mode=session.pressure_mode,
        )
        q_beh = strip_leading_greeting(normalize_question_text(q_beh))
        combined = f"{trans.rstrip()}{q_beh}".strip()
        session.add_qa(
            combined,
            meta={
                "phase": InterviewPhase.BEH_RAG.value,
                "agent": "非技术面试官",
                "kind": "behavioral_rag",
                "rag_index": 0,
            },
        )
        session.beh_rag_asked = 1

        return _last_question(session), False, None, _response_meta()
    #行为RAG阶段：如果未达到数量要求，从池中取下一个问题。
    if session.phase == InterviewPhase.BEH_RAG:
        if session.beh_rag_asked < BEH_RAG_COUNT and session.beh_rag_asked < len(session.beh_rag_pool):
            idx = session.beh_rag_asked
            base = session.beh_rag_pool[idx]
            q = beh_polish_rag(
                session.jd,
                session.resume,
                base,
                index_one_based=idx + 1,
                pressure_mode=session.pressure_mode,
            )
            session.add_qa(
                q,
                meta={
                    "phase": InterviewPhase.BEH_RAG.value,
                    "agent": "非技术面试官",
                    "kind": "behavioral_rag",
                    "rag_index": idx,
                },
            )
            session.beh_rag_asked += 1

            return _last_question(session), False, None, _response_meta()
		## RAG完成，切换到情景故事
        session.phase = InterviewPhase.BEH_STORY
        session.beh_story_round = 1
        hist = _compact_history(session)
        q = generate_scenario_question(
            session.jd,
            session.resume,
            hist,
            round_one_based=session.beh_story_round,
            pressure_mode=session.pressure_mode,
        )
        if not q.strip():
            raise RuntimeError(f"无法生成情景追问。{LLM_NOT_CONFIGURED_HINT}")
        session.add_qa(
            q,
            meta={
                "phase": InterviewPhase.BEH_STORY.value,
                "agent": "非技术面试官",
                "kind": "behavioral_story",
                "round": session.beh_story_round,
            },
        )
        return _last_question(session), False, None, _response_meta()
	#情景故事阶段：如果未达到轮数要求，生成下一轮追问。
    if session.phase == InterviewPhase.BEH_STORY:
        if session.beh_story_round < BEH_STORY_ROUNDS:
            session.beh_story_round += 1
            hist = _compact_history(session)
            q = generate_scenario_question(
                session.jd,
                session.resume,
                hist,
                round_one_based=session.beh_story_round,
                pressure_mode=session.pressure_mode,
            )
            if not q.strip():
                raise RuntimeError(f"无法生成情景追问。{LLM_NOT_CONFIGURED_HINT}")
            session.add_qa(
                q,
                meta={
                    "phase": InterviewPhase.BEH_STORY.value,
                    "agent": "非技术面试官",
                    "kind": "behavioral_story",
                    "round": session.beh_story_round,
                },
            )
            return _last_question(session), False, None, _response_meta()

        session.phase = InterviewPhase.COMPLETED
        end_msg = "本场模拟面试已结束，感谢你的参与。你可以查看完整评估报告。"
        _persist_session(session)
        return None, True, end_msg, _response_meta()

    session.phase = InterviewPhase.COMPLETED
    _persist_session(session)
    return None, True, "面试已结束。", {"phase": InterviewPhase.COMPLETED.value}

#获取会话摘要，返回会话的完整信息，包括所有问答历史和评估结果。
def get_session_summary(session_id: str) -> dict[str, Any]:
    session = get_session(session_id)
    if not session:
        return {}
    return {
        "session_id": session.session_id,
        "jd": session.jd,
        "resume_url": session.resume_url,
        "phase": session.phase.value,
        "question_count": len(session.qa_history),
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat(),
        "qa_history": [
            {
                "question": qa.question,
                "answer": qa.answer,
                "timestamp": qa.timestamp.isoformat(),
                "async_evaluation": qa.async_evaluation,
                "meta": qa.meta,
            }
            for qa in session.qa_history
        ],
    }

#等待评估完成，设置超时时间（默认60秒），轮询检查每个有答案的QA对是否都有评估结果
#每0.2秒检查一次，用于确保在生成最终报告前所有评估都已完成
async def wait_for_pending_evaluations(session_id: str, timeout: float = 60.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        s = get_session(session_id)
        if not s:
            return
        pending = False
        for qa in s.qa_history:
            if qa.answer and qa.async_evaluation is None:
                pending = True
                break
        if not pending:
            return
        await asyncio.sleep(0.2)
