"""面试流程与评估 HTTP 接口。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse, Response

from app.schemas import (
    CreateSessionRequest,
    CreateSessionResponse,
    EvaluationResult,
    InterviewEvaluationResponse,
    NextQuestionRequest,
    NextQuestionResponse,
    ParseResumeResponse,
    SessionSummaryResponse,
    StructuredResume,
)
from app.schemas.evaluation import (
    AbilityAnalysis,
    DimensionCommentary,
    FinalSummary,
    InterviewReplayItem,
    InterviewReplaySegment,
    NonTechnicalRadar,
    TechnicalRadar,
)
from app.services.orchestrator import (
    create_session,
    finish_session,
    get_session,
    get_session_summary,
    submit_answer_and_next_question,
    wait_for_pending_evaluations,
)
from app.services.answer_evaluator import evaluate_single_answer_sync
from app.services.report_service import generate_interview_evaluation
from app.services.report_html import build_single_file_report_html
from app.services.report_pdf import render_pdf_from_markdown
from app.services.report_radar_charts import cleanup_report_assets_for_session, save_radar_images_and_get_links
from app.services.resume_parser import parse_resume_file

router = APIRouter()

#构建评估原始数据
async def _build_evaluation_raw(session_id: str) -> dict[str, Any]:
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")
    if session.phase.value != "completed":
        raise HTTPException(status_code=400, detail="面试尚未结束，无法生成终局报告。")

    await wait_for_pending_evaluations(session_id, timeout=90.0)

    qa_items: list[dict[str, Any]] = []
    for qa in session.qa_history:
        qa_items.append(
            {
                "question": qa.question,
                "answer": qa.answer,
                "meta": qa.meta or {},
                "async_evaluation": qa.async_evaluation,
            }
        )

    answered = [x for x in qa_items if x.get("answer")]
    if not answered:
        raise HTTPException(status_code=400, detail="没有已回答的记录。")

    try:
        return generate_interview_evaluation(
            session_id=session_id,
            jd=session.jd,
            resume=session.resume,
            resume_url=session.resume_url,
            pressure_mode=session.pressure_mode,
            qa_items=qa_items,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成评估失败: {e}") from e

#标准化简历数据
def _normalize_resume(resume_input: Any) -> str | dict[str, Any]:
    if hasattr(resume_input, "model_dump"):
        return resume_input.model_dump()
    if hasattr(resume_input, "dict"):
        return resume_input.dict()
    return resume_input

#转换为评估响应模型
def _to_evaluation_response(data: dict[str, Any]) -> InterviewEvaluationResponse:
    fs = data.get("final_summary") or {}
    dc = data.get("dimension_commentary") or {}
    replay_raw = data.get("interview_replay") or []
    replay: list[InterviewReplayItem] = []
    for item in replay_raw:
        seg_raw = item.get("segments")
        if seg_raw:
            replay.append(
                InterviewReplayItem(
                    question=item.get("question", ""),
                    answer=item.get("answer", ""),
                    score=float(item.get("score", 0)),
                    evaluation=item.get("evaluation", ""),
                    improvement=item.get("improvement", ""),
                    segments=[InterviewReplaySegment(**x) for x in seg_raw],
                )
            )
        else:
            replay.append(
                InterviewReplayItem(
                    question=item.get("question", ""),
                    answer=item.get("answer", ""),
                    score=float(item.get("score", 0)),
                    evaluation=item.get("evaluation", ""),
                    improvement=item.get("improvement", ""),
                    segments=None,
                )
            )
    return InterviewEvaluationResponse(
        session_id=data["session_id"],
        overall_score=float(data["overall_score"]),
        technical_radar=TechnicalRadar(**data["technical_radar"]),
        non_technical_radar=NonTechnicalRadar(**data["non_technical_radar"]),
        ability_analysis=AbilityAnalysis(
            technical=data.get("ability_analysis", {}).get("technical", {}),
            non_technical=data.get("ability_analysis", {}).get("non_technical", {}),
        ),
        dimension_commentary=DimensionCommentary(
            technical_overview=dc.get("technical_overview", ""),
            non_technical_overview=dc.get("non_technical_overview", ""),
        ),
        interview_replay=replay,
        final_summary=FinalSummary(
            total_comment=fs.get("total_comment", ""),
            comprehensive_suggestions=fs.get("comprehensive_suggestions", ""),
        ),
        report_markdown=data.get("report_markdown", ""),
        jd=data.get("jd", ""),
        resume_url=data.get("resume_url"),
    )


def _store_practice_evaluation(sess: Any, qa: Any, ev: dict[str, Any]) -> None:
    """练习模式已同步评估过的答案直接回写，避免报告阶段重复等待后台评估。"""
    meta = dict(qa.meta or {})
    segs = meta.get("segments")
    if isinstance(segs, list) and segs:
        for seg in reversed(segs):
            if str(seg.get("answer") or "").strip():
                seg["async_evaluation"] = ev
                break
        meta["segments"] = segs
        qa.meta = meta
    qa.async_evaluation = ev
    try:
        from app.services.persistence import save_session

        save_session(
            sess.session_id,
            {
                "session_id": sess.session_id,
                "jd": sess.jd,
                "resume": sess.resume,
                "resume_url": sess.resume_url,
                "pressure_mode": sess.pressure_mode,
                "phase": sess.phase.value,
                "tech_rag_pool": sess.tech_rag_pool,
                "beh_rag_pool": sess.beh_rag_pool,
                "tech_rag_asked": sess.tech_rag_asked,
                "tech_project_index": sess.tech_project_index,
                "beh_rag_asked": sess.beh_rag_asked,
                "beh_story_index": sess.beh_story_index,
                "qa_history": [
                    {
                        "question": item.question,
                        "answer": item.answer,
                        "timestamp": item.timestamp.isoformat(),
                        "async_evaluation": item.async_evaluation,
                        "meta": item.meta,
                    }
                    for item in sess.qa_history
                ],
                "created_at": sess.created_at.isoformat(),
                "updated_at": sess.updated_at.isoformat(),
            },
        )
    except Exception:
        pass


@router.post(
    "/session",
    response_model=CreateSessionResponse,
    summary="创建面试会话并返回第一题",
)
def post_create_session(body: CreateSessionRequest) -> CreateSessionResponse:
    try:
        resume_input = _normalize_resume(body.resume)
        sid, first_q = create_session(
            jd=body.jd,
            resume=resume_input,
            resume_url=body.resume_url,
            pressure_mode=body.pressure_mode,
            background_add_task=None,
        )
        sess = get_session(sid)
        phase = sess.phase.value if sess else ""
        return CreateSessionResponse(session_id=sid, first_question=first_q, phase=phase)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建会话失败: {e}") from e


@router.post(
    "/answer",
    response_model=NextQuestionResponse,
    summary="提交上一题回答并获取下一题",
)
def post_answer(body: NextQuestionRequest, background_tasks: BackgroundTasks) -> NextQuestionResponse:
    try:
        q, ended, end_msg, meta = submit_answer_and_next_question(
            body.session_id,
            body.user_answer,
            background_add_task=background_tasks.add_task,
        )
        sess = get_session(body.session_id)
        n = len(sess.qa_history) if sess else 0
        
        # 练习模式同步评估：评估刚才提交的回答
        evaluation_result = None
        if sess and sess.qa_history and len(sess.qa_history) >= 2:
            prev_qa = sess.qa_history[-2]  # 上一题（刚回答的）
            prev_meta = prev_qa.meta or {}
            if prev_qa.answer:
                try:
                    ev = evaluate_single_answer_sync(
                        question=prev_qa.question,
                        answer=prev_qa.answer or "",
                        jd=sess.jd,
                        resume=sess.resume,
                        agent_label=str(prev_meta.get("agent", "")),
                        phase=str(prev_meta.get("phase", "")),
                    )
                    evaluation_result = EvaluationResult(
                        score=ev.get("score"),
                        evaluation=ev.get("evaluation", ""),
                        improvement=ev.get("improvement", ""),
                        evidence=ev.get("evidence", ""),
                        dimension_scores=ev.get("dimension_scores", {}),
                        agent=ev.get("agent", ""),
                        phase=ev.get("phase", ""),
                    )
                    _store_practice_evaluation(sess, prev_qa, ev)
                except Exception as eval_err:
                    pass
        
        if ended:
            return NextQuestionResponse(
                question=end_msg or "",
                question_number=n,
                is_follow_up=False,
                interview_ended=True,
                end_message=end_msg,
                phase=meta.get("phase", ""),
                evaluation=evaluation_result,
            )
        last_meta = (sess.qa_history[-1].meta if sess and sess.qa_history else {}) or {}
        kind = str(last_meta.get("kind", ""))
        segs = last_meta.get("segments")
        # 有分段时：当前展示为最后一段题干，len>1 即追问轮（与 _last_question 一致）
        if isinstance(segs, list) and len(segs) > 1:
            is_fu = True
        elif isinstance(segs, list) and len(segs) == 1:
            is_fu = False
        else:
            try:
                rnd = int(last_meta.get("round") or 1)
            except (TypeError, ValueError):
                rnd = 1
            if kind == "tech_project":
                if "is_follow_up" in last_meta:
                    is_fu = bool(last_meta.get("is_follow_up"))
                else:
                    is_fu = rnd >= 2
            elif kind == "behavioral_story":
                is_fu = rnd >= 2
            else:
                is_fu = False
        return NextQuestionResponse(
            question=q or "",
            question_number=n,
            is_follow_up=is_fu,
            interview_ended=False,
            end_message=None,
            phase=meta.get("phase", ""),
            evaluation=evaluation_result,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"提交失败: {e}") from e


@router.post(
    "/session/{session_id}/finish",
    response_model=NextQuestionResponse,
    summary="提前结束练习并允许生成当前报告",
)
def post_finish_session(session_id: str) -> NextQuestionResponse:
    try:
        answered_count, message = finish_session(session_id)
        return NextQuestionResponse(
            question=message,
            question_number=answered_count,
            is_follow_up=False,
            interview_ended=True,
            end_message=message,
            phase="completed",
            evaluation=None,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"提前结束失败: {e}") from e


@router.get(
    "/session/{session_id}",
    response_model=SessionSummaryResponse,
    summary="获取会话摘要（含异步评估）",
)
def get_session_info(session_id: str) -> SessionSummaryResponse:
    summary = get_session_summary(session_id)
    if not summary:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")
    return SessionSummaryResponse(**summary)


@router.get(
    "/session/{session_id}/evaluation",
    response_model=InterviewEvaluationResponse,
    summary="终局综合评估（Markdown + 结构化维度）",
)
async def get_evaluation(session_id: str) -> InterviewEvaluationResponse:
    raw = await _build_evaluation_raw(session_id)
    return _to_evaluation_response(raw)


@router.get(
    "/session/{session_id}/report.md",
    summary="下载 Markdown 评估报告（纯文本）",
    response_class=PlainTextResponse,
)
async def download_report_markdown(session_id: str) -> PlainTextResponse:
    raw = await _build_evaluation_raw(session_id)
    # 确保 markdown 中引用的雷达图文件存在（可能此前被 PDF 下载后清理）。
    save_radar_images_and_get_links(
        session_id=session_id,
        technical_radar=raw.get("technical_radar") or {},
        non_technical_radar=raw.get("non_technical_radar") or {},
        assets_dir=(Path(__file__).resolve().parents[2] / ".cache" / "report_assets"),
    )
    md = raw.get("report_markdown", "")
    return PlainTextResponse(
        content=md,
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="interview_report_{session_id}.md"',
        },
    )


@router.get(
    "/session/{session_id}/report.html",
    summary="下载单文件 HTML 评估报告（内嵌图片）",
    response_class=HTMLResponse,
)
async def download_report_html(session_id: str) -> HTMLResponse:
    raw = await _build_evaluation_raw(session_id)
    # 确保 markdown 中引用的雷达图文件存在（可能此前被 PDF 下载后清理）。
    save_radar_images_and_get_links(
        session_id=session_id,
        technical_radar=raw.get("technical_radar") or {},
        non_technical_radar=raw.get("non_technical_radar") or {},
        assets_dir=(Path(__file__).resolve().parents[2] / ".cache" / "report_assets"),
    )
    md = raw.get("report_markdown", "")
    html_doc = build_single_file_report_html(
        md,
        base_dir=(Path(__file__).resolve().parents[2] / ".cache"),
    )
    return HTMLResponse(
        content=html_doc,
        headers={
            "Content-Disposition": f'attachment; filename="interview_report_{session_id}.html"',
        },
    )


@router.get(
    "/session/{session_id}/report.pdf",
    summary="下载单文件 PDF 评估报告",
)
async def download_report_pdf(session_id: str) -> Response:
    raw = await _build_evaluation_raw(session_id)
    md = raw.get("report_markdown", "")
    # 若此前已清理过该会话图片，先按当前评估结果重新落盘，确保本次 PDF 可带图。
    save_radar_images_and_get_links(
        session_id=session_id,
        technical_radar=raw.get("technical_radar") or {},
        non_technical_radar=raw.get("non_technical_radar") or {},
        assets_dir=(Path(__file__).resolve().parents[2] / ".cache" / "report_assets"),
    )
    try:
        pdf_bytes = render_pdf_from_markdown(
            md,
            base_dir=(Path(__file__).resolve().parents[2] / ".cache"),
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    # 生成成功后，清理该会话临时雷达图，避免服务器长期堆积。
    cleanup_report_assets_for_session(
        session_id,
        assets_dir=(Path(__file__).resolve().parents[2] / ".cache" / "report_assets"),
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="interview_report_{session_id}.pdf"',
        },
    )


@router.post(
    "/parse-resume",
    response_model=ParseResumeResponse,
    summary="上传并解析 PDF 简历",
)
async def post_parse_resume(file: UploadFile = File(...)) -> ParseResumeResponse:
    try:
        file_content = await file.read()
        file_type = file.content_type or file.filename or ""
        file_type_lower = file_type.lower()
        if not ("pdf" in file_type_lower or file_type_lower.endswith(".pdf")):
            raise HTTPException(
                status_code=400,
                detail="目前仅支持 PDF 格式的简历文件。",
            )
        structured_resume_dict = parse_resume_file(file_content, file_type)
        structured_resume = StructuredResume(**structured_resume_dict)
        return ParseResumeResponse(
            structured_resume=structured_resume,
            raw_text=structured_resume.raw_text,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"简历解析失败: {e}") from e
