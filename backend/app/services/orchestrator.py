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
# 面试节奏（RAG 题为题库独立题，无追问；深挖/情景为「话题内主问 + 最多 2 次追问」）
TECH_RAG_COUNT = 1  # 技术题库独立题数量（逐题立即下一题，不依赖上一题异步评估完成）
TECH_PROJECT_COUNT = 1  # 技术深挖：要拷打的项目数量（每项目 1 道主问 + 最多 2 次追问后换下一项目）
TECH_PROJECT_MAX_FOLLOWUPS = 2  # 每个项目允许的追问次数（不含主问）
BEH_RAG_COUNT = 1  # 行为题库独立题数量
BEH_STORY_COUNT = 1  # 行为情景：要展开的话题数量（每话题 1 道主问 + 最多 2 次追问后换下一话题）
BEH_STORY_MAX_FOLLOWUPS = 2  # 每个情景话题允许的追问次数（不含主问）


def _tech_project_segment_cap() -> int:
    """单项目内总轮数 = 1 主问 + N 追问。"""
    return 1 + TECH_PROJECT_MAX_FOLLOWUPS


def _beh_story_segment_cap() -> int:
    """单情景话题内总轮数 = 1 主问 + N 追问。"""
    return 1 + BEH_STORY_MAX_FOLLOWUPS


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
    user_id: str | None = None
    interview_mode: str = "full"
    practice_focus_keywords: list[str] = field(default_factory=list)
    practice_behavior_focus: list[str] = field(default_factory=list)
    practice_jd_supplement: str = ""
    phase: InterviewPhase = InterviewPhase.SELF_INTRO
    tech_rag_pool: list[str] = field(default_factory=list)
    beh_rag_pool: list[str] = field(default_factory=list)
    tech_rag_asked: int = 0 #已问技术RAG问题数
    tech_project_index: int = 0  # 当前技术深挖项目序号（1..TECH_PROJECT_COUNT；0 表示尚未进入项目深挖）
    beh_rag_asked: int = 0 #已问行为RAG问题数
    beh_story_index: int = 0  # 当前行为情景话题序号（1..BEH_STORY_COUNT；0 表示尚未进入情景）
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
        last = self.qa_history[-1]
        lm = dict(last.meta or {})
        lm["segments"] = [{"question": q, "answer": "", "async_evaluation": None}]
        last.meta = lm
        self.updated_at = datetime.now()
        _persist_session(self)
    #更新最后一个问题的答案。
    def update_last_answer(self, answer: str) -> None:
        if self.qa_history:
            self.qa_history[-1].answer = answer
            self.updated_at = datetime.now()
            _persist_session(self)


def _ensure_segments(qa: QAPair) -> list[dict[str, Any]]:
    """保证 meta['segments'] 存在；旧数据从拼接题干/答案迁移。"""
    meta = dict(qa.meta or {})
    raw = meta.get("segments")
    if isinstance(raw, list) and raw:
        out: list[dict[str, Any]] = []
        for s in raw:
            if not isinstance(s, dict):
                continue
            out.append(
                {
                    "question": str(s.get("question") or ""),
                    "answer": str(s.get("answer") or ""),
                    "async_evaluation": s.get("async_evaluation"),
                }
            )
        if out:
            meta["segments"] = out
            qa.meta = meta
            return out
    q_full = qa.question or ""
    a_full = qa.answer or ""
    if "\n\n【追问】" in q_full:
        q_parts = [p.strip() for p in q_full.split("\n\n【追问】")]
        a_parts = [p.strip() for p in a_full.split("\n\n【追问回复】")] if a_full else []
        segs: list[dict[str, Any]] = []
        for i, qp in enumerate(q_parts):
            aa = a_parts[i] if i < len(a_parts) else ""
            ev = qa.async_evaluation if i == len(q_parts) - 1 else None
            segs.append({"question": qp, "answer": aa, "async_evaluation": ev})
        meta["segments"] = segs
        qa.meta = meta
        return segs
    segs = [{"question": q_full, "answer": a_full, "async_evaluation": qa.async_evaluation}]
    meta["segments"] = segs
    qa.meta = meta
    return segs


def _sync_concat_from_segments(session: InterviewSession) -> None:
    """根据 segments 回写拼接后的 question/answer 与顶层 async_evaluation（取最后一段有评估的结果）。"""
    if not session.qa_history:
        return
    qa = session.qa_history[-1]
    meta = dict(qa.meta or {})
    segs = meta.get("segments")
    if not isinstance(segs, list) or not segs:
        return
    sep_q = "\n\n【追问】"
    sep_a = "\n\n【追问回复】"
    qa.question = str(segs[0].get("question") or "")
    for s in segs[1:]:
        qa.question = qa.question.rstrip() + sep_q + str(s.get("question") or "")
    parts_a = [(str(s.get("answer") or "")).strip() for s in segs]
    qa.answer = parts_a[0] if parts_a else ""
    for part in parts_a[1:]:
        if part:
            qa.answer = (qa.answer or "").rstrip() + sep_a + part
    ev_last = None
    for s in reversed(segs):
        if s.get("async_evaluation") is not None:
            ev_last = s.get("async_evaluation")
            break
    qa.async_evaluation = ev_last
    qa.meta = meta
    session.updated_at = datetime.now()
    _persist_session(session)


def _apply_user_answer_to_last_pair(session: InterviewSession, user_answer: str) -> int:
    """将用户回答写入最后一题对应 segment，并回写拼接字段。返回本次写入的 segment 下标（供异步单题评估）。"""
    if not session.qa_history:
        raise ValueError("会话状态异常：无问题记录")
    qa = session.qa_history[-1]
    meta = dict(qa.meta or {})
    segs = _ensure_segments(qa)
    ua = (user_answer or "").strip()
    if meta.get("followup_answer_pending"):
        segs[-1]["answer"] = ua
        segs[-1]["async_evaluation"] = None
        meta["followup_answer_pending"] = False
        idx = len(segs) - 1
    else:
        segs[0]["answer"] = ua
        segs[0]["async_evaluation"] = None
        idx = 0
    meta["segments"] = segs
    qa.meta = meta
    _sync_concat_from_segments(session)
    return idx


def append_followup_to_last_question(
    session: InterviewSession,
    followup_text: str,
    meta_patch: dict[str, Any] | None = None,
) -> None:
    """在同一 QAPair 上追加追问题干（不增加 qa_history 条数），并标记等待追问回答。"""
    if not session.qa_history:
        raise ValueError("会话状态异常：无问题记录")
    qa = session.qa_history[-1]
    meta = dict(qa.meta or {})
    if meta_patch:
        meta.update(meta_patch)
    fq = normalize_question_text(followup_text)
    kind = str(meta.get("kind", ""))
    if kind in ("behavioral_rag", "behavioral_story"):
        fq = strip_leading_greeting(fq)
    segs = _ensure_segments(qa)
    segs.append({"question": fq, "answer": "", "async_evaluation": None})
    meta["segments"] = segs
    meta["followup_answer_pending"] = True
    qa.meta = meta
    _sync_concat_from_segments(session)


def _answered_segments_count(qa: QAPair) -> int:
    segs = _ensure_segments(qa)
    return sum(1 for s in segs if str(s.get("answer") or "").strip())


#内存存储所有面试会话，使用session_id作为键。 
_sessions: dict[str, InterviewSession] = {}


def _jd_for_prompt(session: InterviewSession) -> str:
    """练习模式在 JD 后附加薄弱说明，供 LLM 与出题使用；报告仍以原始 jd 为准。"""
    sup = (session.practice_jd_supplement or "").strip()
    if session.interview_mode == "practice" and sup:
        return f"{session.jd}\n\n【本场为练习模式，请侧重以下薄弱能力】{sup}"
    return session.jd


def _serialize_session(session: InterviewSession) -> dict[str, Any]:
    return {
        "session_id": session.session_id,
        "jd": session.jd,
        "resume": session.resume,
        "resume_url": session.resume_url,
        "pressure_mode": session.pressure_mode,
        "user_id": session.user_id,
        "interview_mode": session.interview_mode,
        "practice_focus_keywords": session.practice_focus_keywords,
        "practice_behavior_focus": session.practice_behavior_focus,
        "practice_jd_supplement": session.practice_jd_supplement,
        "phase": session.phase.value,
        "tech_rag_pool": session.tech_rag_pool,
        "beh_rag_pool": session.beh_rag_pool,
        "tech_rag_asked": session.tech_rag_asked,
        "tech_project_index": session.tech_project_index,
        "beh_rag_asked": session.beh_rag_asked,
        "beh_story_index": session.beh_story_index,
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
        user_id=data.get("user_id"),
        interview_mode=str(data.get("interview_mode") or "full"),
        practice_focus_keywords=list(data.get("practice_focus_keywords") or []),
        practice_behavior_focus=list(data.get("practice_behavior_focus") or []),
        practice_jd_supplement=str(data.get("practice_jd_supplement") or ""),
        phase=phase,
        tech_rag_pool=list(data.get("tech_rag_pool") or []),
        beh_rag_pool=list(data.get("beh_rag_pool") or []),
        tech_rag_asked=int(data.get("tech_rag_asked") or 0),
        tech_project_index=int(
            data.get("tech_project_index")
            if data.get("tech_project_index") is not None
            else (data.get("tech_project_round") or 0)
        ),
        beh_rag_asked=int(data.get("beh_rag_asked") or 0),
        beh_story_index=int(
            data.get("beh_story_index")
            if data.get("beh_story_index") is not None
            else (data.get("beh_story_round") or 0)
        ),
        qa_history=qa_history,
        created_at=created_at,
        updated_at=updated_at,
    )


_completed_session_hooks: set[str] = set()


def _persist_session(session: InterviewSession) -> None:
    try:
        save_session(session.session_id, _serialize_session(session))
    except Exception:
        pass
    if session.phase == InterviewPhase.COMPLETED and session.session_id:
        if session.session_id not in _completed_session_hooks:
            _completed_session_hooks.add(session.session_id)
            try:
                from app.services.interview_record_service import on_interview_completed

                on_interview_completed(session)
            except Exception:
                pass


def _current_round_question_text(concat_question: str) -> str:
    """从拼接题干中取「当前轮」展示用文案：若有【追问】分隔，只保留最后一段（追问轮不重复展示主问）。"""
    t = (concat_question or "").strip()
    if "\n\n【追问】" in t:
        return t.split("\n\n【追问】")[-1].strip()
    return t


def _last_question(session: InterviewSession) -> str:
    """返回给客户端的「当前一题」：追问时只显示本轮追问，不重复主问、不带【追问】标记。"""
    if not session.qa_history:
        return ""
    qa = session.qa_history[-1]
    meta = qa.meta or {}
    segs = meta.get("segments")
    if isinstance(segs, list) and segs:
        last_q = str(segs[-1].get("question") or "").strip()
        if last_q:
            return last_q
    return _current_round_question_text(qa.question or "")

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


def _first_behavioral_round_after_technical(
    session: InterviewSession,
) -> tuple[str | None, bool, str | None, dict[str, Any]]:
    """技术面试结束：进入行为 RAG 首题（或拼接交接语后的情景首题）。"""
    session.phase = InterviewPhase.BEH_RAG
    session.beh_rag_asked = 0
    session.tech_project_index = 0
    trans = transition_from_technical(
        _jd_for_prompt(session), session.resume, pressure_mode=session.pressure_mode
    )
    trans = strip_leading_greeting(normalize_question_text(trans))
    if not session.beh_rag_pool:
        if BEH_STORY_COUNT <= 0:
            session.phase = InterviewPhase.COMPLETED
            _persist_session(session)
            return (
                None,
                True,
                "本场模拟面试已结束，感谢你的参与。你可以查看完整评估报告。",
                {"phase": InterviewPhase.COMPLETED.value},
            )
        session.phase = InterviewPhase.BEH_STORY
        session.beh_story_index = 1
        hist = _compact_history(session)
        q = generate_scenario_question(
            _jd_for_prompt(session),
            session.resume,
            hist,
            story_index=1,
            within_story_turn=1,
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
                "story_index": 1,
            },
        )
        return _last_question(session), False, None, {"phase": session.phase.value}
    first_b = session.beh_rag_pool[0]
    q_beh = beh_polish_rag(
        _jd_for_prompt(session),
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
    return _last_question(session), False, None, {"phase": session.phase.value}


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
    segment_index: int | None,
    bg: Callable[..., Any] | None,
) -> None:
    if bg is None:
        return

    def _job() -> None:
        sess = _sessions.get(session_id)
        if not sess or qa_index < 0 or qa_index >= len(sess.qa_history):
            return
        qa = sess.qa_history[qa_index]
        meta = dict(qa.meta or {})
        segs = meta.get("segments")
        try:
            if (
                isinstance(segs, list)
                and segment_index is not None
                and 0 <= segment_index < len(segs)
            ):
                seg = segs[segment_index]
                ev = evaluate_single_answer_sync(
                    question=str(seg.get("question") or ""),
                    answer=str(seg.get("answer") or ""),
                    jd=_jd_for_prompt(sess),
                    resume=sess.resume,
                    agent_label=str(meta.get("agent", "")),
                    phase=str(meta.get("phase", "")),
                )
                seg["async_evaluation"] = ev
                meta["segments"] = segs
                qa.meta = meta
                qa.async_evaluation = ev
            else:
                ev = evaluate_single_answer_sync(
                    question=qa.question,
                    answer=qa.answer or "",
                    jd=_jd_for_prompt(sess),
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
    user_id: str | None = None,
    interview_mode: str = "full",
    practice_focus_keywords: list[str] | None = None,
    practice_behavior_focus: list[str] | None = None,
    practice_jd_supplement: str = "",
    background_add_task: Callable[..., Any] | None = None,
) -> tuple[str, str]:
    sid = str(uuid.uuid4())
    mode = (pressure_mode or "normal").lower().strip()
    if mode not in {"gentle", "normal", "stress"}:
        mode = "normal"

    im = (interview_mode or "full").lower().strip()
    if im not in ("full", "practice"):
        im = "full"

    extra_kw = list(practice_focus_keywords or [])
    beh_kw = list(practice_behavior_focus or [])
    if im == "practice":
        tech_pool = retrieve_technical_questions(
            jd,
            resume,
            top_k=max(TECH_RAG_COUNT + 2, 6),
            extra_keywords=extra_kw if extra_kw else None,
        )
        beh_pool = retrieve_behavioral_questions(
            jd,
            resume,
            top_k=max(BEH_RAG_COUNT + 2, 5),
            focus_keywords=beh_kw if beh_kw else None,
        )
    else:
        tech_pool = retrieve_technical_questions(jd, resume, top_k=max(TECH_RAG_COUNT + 2, 6))
        beh_pool = retrieve_behavioral_questions(jd, resume, top_k=max(BEH_RAG_COUNT + 2, 5))

    session = InterviewSession(
        session_id=sid,
        jd=jd,
        resume=resume,
        resume_url=resume_url,
        pressure_mode=mode,
        user_id=user_id,
        interview_mode=im,
        practice_focus_keywords=extra_kw,
        practice_behavior_focus=beh_kw,
        practice_jd_supplement=practice_jd_supplement or "",
        phase=InterviewPhase.SELF_INTRO,
        tech_rag_pool=tech_pool,
        beh_rag_pool=beh_pool,
    )
    _sessions[sid] = session

    opener = opening_message(_jd_for_prompt(session), resume, pressure_mode=mode)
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
    # 更新最后一题答案：同一题下的追问回答会接在上一段回答之后，不新增一条 qa_history。
    seg_idx = _apply_user_answer_to_last_pair(session, user_answer)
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

    _schedule_async_eval(session_id, qa_index, seg_idx, _bg_wrapper)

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
                _jd_for_prompt(session),
                session.resume,
                base,
                index_one_based=idx + 1,
                pressure_mode=session.pressure_mode,
            )
        else:
            # 技术题库抽取不足：使用技术栈生成兜底通用题目
            tech_keywords = extract_tech_stack_keywords(session.jd, session.resume)
            q = generate_tech_stack_question(
                _jd_for_prompt(session),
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
                    _jd_for_prompt(session),
                    session.resume,
                    base,
                    index_one_based=idx + 1,
                    pressure_mode=session.pressure_mode,
                )
            else:
                # 题库不足：补齐通用技术题
                tech_keywords = extract_tech_stack_keywords(session.jd, session.resume)
                q = generate_tech_stack_question(
                    _jd_for_prompt(session),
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
        # RAG 阶段完成：进入技术项目深挖，或直接开始行为面试
        if TECH_PROJECT_COUNT <= 0:
            return _first_behavioral_round_after_technical(session)
        session.phase = InterviewPhase.TECH_PROJECT
        session.tech_project_index = 1
        hist = _compact_history(session)
        q, tech_fu = generate_project_grilling_question(
            _jd_for_prompt(session),
            session.resume,
            hist,
            project_index=1,
            within_project_turn=1,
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
                "project_index": 1,
                "is_follow_up": bool(tech_fu),
            },
        )
        return _last_question(session), False, None, _response_meta()
    # 项目深挖：每项目 1 主问 + 最多 TECH_PROJECT_MAX_FOLLOWUPS 次追问，再换下一项目
    if session.phase == InterviewPhase.TECH_PROJECT:
        last = session.qa_history[-1]
        meta = last.meta or {}
        if meta.get("kind") != "tech_project":
            raise RuntimeError("会话状态异常：项目深挖阶段缺少项目题记录")
        cap = _tech_project_segment_cap()
        n_ans = _answered_segments_count(last)
        if n_ans < cap:
            wip = n_ans + 1
            hist = _compact_history(session)
            q, tech_fu = generate_project_grilling_question(
                _jd_for_prompt(session),
                session.resume,
                hist,
                project_index=session.tech_project_index,
                within_project_turn=wip,
                pressure_mode=session.pressure_mode,
            )
            if not q.strip():
                raise RuntimeError(f"无法生成项目深挖追问。{LLM_NOT_CONFIGURED_HINT}")
            append_followup_to_last_question(
                session,
                q,
                meta_patch={
                    "phase": InterviewPhase.TECH_PROJECT.value,
                    "agent": "技术面试官",
                    "kind": "tech_project",
                    "project_index": session.tech_project_index,
                    "is_follow_up": True,
                },
            )
            return _last_question(session), False, None, _response_meta()
        if session.tech_project_index < TECH_PROJECT_COUNT:
            session.tech_project_index += 1
            hist = _compact_history(session)
            q, tech_fu = generate_project_grilling_question(
                _jd_for_prompt(session),
                session.resume,
                hist,
                project_index=session.tech_project_index,
                within_project_turn=1,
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
                    "project_index": session.tech_project_index,
                    "is_follow_up": bool(tech_fu),
                },
            )
            return _last_question(session), False, None, _response_meta()
        return _first_behavioral_round_after_technical(session)
    #行为RAG阶段：如果未达到数量要求，从池中取下一个问题。
    if session.phase == InterviewPhase.BEH_RAG:
        if session.beh_rag_asked < BEH_RAG_COUNT and session.beh_rag_asked < len(session.beh_rag_pool):
            idx = session.beh_rag_asked
            base = session.beh_rag_pool[idx]
            q = beh_polish_rag(
                _jd_for_prompt(session),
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
        ## 行为 RAG 完成：进入情景深挖（或结束面试）
        if BEH_STORY_COUNT <= 0:
            session.phase = InterviewPhase.COMPLETED
            end_msg = "本场模拟面试已结束，感谢你的参与。你可以查看完整评估报告。"
            _persist_session(session)
            return None, True, end_msg, _response_meta()
        session.phase = InterviewPhase.BEH_STORY
        session.beh_story_index = 1
        hist = _compact_history(session)
        q = generate_scenario_question(
            _jd_for_prompt(session),
            session.resume,
            hist,
            story_index=1,
            within_story_turn=1,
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
                "story_index": 1,
            },
        )
        return _last_question(session), False, None, _response_meta()
    # 情景故事：每话题 1 主问 + 最多 BEH_STORY_MAX_FOLLOWUPS 次追问，再换下一话题
    if session.phase == InterviewPhase.BEH_STORY:
        last = session.qa_history[-1]
        meta = last.meta or {}
        if meta.get("kind") != "behavioral_story":
            raise RuntimeError("会话状态异常：情景阶段缺少情景题记录")
        cap = _beh_story_segment_cap()
        n_ans = _answered_segments_count(last)
        if n_ans < cap:
            wip = n_ans + 1
            hist = _compact_history(session)
            q = generate_scenario_question(
                _jd_for_prompt(session),
                session.resume,
                hist,
                story_index=session.beh_story_index,
                within_story_turn=wip,
                pressure_mode=session.pressure_mode,
            )
            if not q.strip():
                raise RuntimeError(f"无法生成情景追问。{LLM_NOT_CONFIGURED_HINT}")
            append_followup_to_last_question(
                session,
                q,
                meta_patch={
                    "phase": InterviewPhase.BEH_STORY.value,
                    "agent": "非技术面试官",
                    "kind": "behavioral_story",
                    "story_index": session.beh_story_index,
                },
            )
            return _last_question(session), False, None, _response_meta()
        if session.beh_story_index < BEH_STORY_COUNT:
            session.beh_story_index += 1
            hist = _compact_history(session)
            q = generate_scenario_question(
                _jd_for_prompt(session),
                session.resume,
                hist,
                story_index=session.beh_story_index,
                within_story_turn=1,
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
                    "story_index": session.beh_story_index,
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
        "interview_mode": session.interview_mode,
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
            segs = (qa.meta or {}).get("segments")
            if isinstance(segs, list) and segs:
                for seg in segs:
                    if (seg.get("answer") or "").strip() and seg.get("async_evaluation") is None:
                        pending = True
                        break
                if pending:
                    break
            elif qa.answer and qa.async_evaluation is None:
                pending = True
                break
        if not pending:
            return
        await asyncio.sleep(0.2)
