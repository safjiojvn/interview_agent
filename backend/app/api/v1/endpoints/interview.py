from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import PlainTextResponse

from app.schemas.interview import (
    CreateSessionRequest,
    CreateSessionResponse,
    InterviewEvaluationResponse,
    NextQuestionRequest,
    NextQuestionResponse,
    ParseResumeResponse,
    SessionSummaryResponse,
    StructuredResume,
)
from app.services.interview.evaluation import generate_interview_evaluation
from app.services.interview.session import (
    create_interview_session,
    generate_next_question,
    get_session,
    get_session_summary,
)
from app.services.llm.interviewer import analyze_position_and_greet
from app.services.resume.parser import parse_resume_file

router = APIRouter()


@router.post(
    "/create-session",
    response_model=CreateSessionResponse,
    summary="创建面试会话并获取第一个问题",
    description="根据岗位描述和简历创建面试会话，并生成第一个问题。",
)
def post_create_session(body: CreateSessionRequest) -> CreateSessionResponse:
    try:
        resume_input = body.resume
        if hasattr(resume_input, "model_dump"):
            resume_input = resume_input.model_dump()
        elif hasattr(resume_input, "dict"):
            resume_input = resume_input.dict()

        first_question = analyze_position_and_greet(jd=body.jd, resume=resume_input)
        session_id = create_interview_session(
            jd=body.jd,
            resume=resume_input,
            initial_question=first_question,
            pressure_mode=body.pressure_mode,
        )
        return CreateSessionResponse(session_id=session_id, first_question=first_question)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建会话失败: {str(e)}") from e


@router.post(
    "/next-question",
    response_model=NextQuestionResponse,
    summary="获取下一个问题（基于用户回答）",
    description="根据用户对上一个问题的回答，生成下一个问题。这是交互式面试流程的核心接口。",
)
def post_next_question(body: NextQuestionRequest) -> NextQuestionResponse:
    try:
        next_question, interview_ended, end_message, is_follow_up = generate_next_question(
            session_id=body.session_id,
            user_answer=body.user_answer,
        )

        session_summary = get_session_summary(body.session_id)
        question_number = session_summary.get("question_count", 0)

        if interview_ended and end_message:
            return NextQuestionResponse(
                question=end_message,
                question_number=question_number,
                is_follow_up=False,
                interview_ended=True,
                end_message=end_message,
            )
        return NextQuestionResponse(
            question=next_question or "",
            question_number=question_number,
            is_follow_up=is_follow_up,
            interview_ended=False,
            end_message=None,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成问题失败: {str(e)}") from e


@router.get(
    "/session/{session_id}",
    response_model=SessionSummaryResponse,
    summary="获取会话摘要",
    description="获取面试会话的详细信息，包括所有问答历史。",
)
def get_session_info(session_id: str) -> SessionSummaryResponse:
    summary = get_session_summary(session_id)
    if not summary:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")
    return SessionSummaryResponse(**summary)


@router.get(
    "/session/{session_id}/evaluation",
    response_model=InterviewEvaluationResponse,
    summary="查看面试评估结果",
    description="面试结束后，根据会话 ID 获取完整评估结果：综合得分、技术/非技术雷达图、能力分析、面试复盘、总点评与提升建议。单题评估等逻辑在内部完成，不对外暴露。",
)
def get_session_evaluation(session_id: str) -> InterviewEvaluationResponse:
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")

    qa_list = [(qa.question, qa.answer) for qa in session.qa_history]
    answered = [x for x in qa_list if x[1]]
    if not answered:
        raise HTTPException(status_code=400, detail="没有已回答的问题，无法生成评估。")

    resume_input = session.resume
    if hasattr(resume_input, "model_dump"):
        resume_input = resume_input.model_dump()
    elif hasattr(resume_input, "dict"):
        resume_input = resume_input.dict()

    try:
        # 带上每题的 meta（来自 Director 输出），供评估阶段使用出题意图/能力标签等信息
        qa_with_meta: list[dict[str, Any]] = []
        for qa in session.qa_history:
            qa_with_meta.append(
                {
                    "question": qa.question,
                    "answer": qa.answer,
                    "meta": qa.meta or {},
                }
            )

        result = generate_interview_evaluation(
            session_id=session_id,
            jd=session.jd,
            resume=resume_input,
            qa_items=qa_with_meta,
        )
        result["question_count"] = len(session.qa_history)
        return InterviewEvaluationResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成评估失败: {str(e)}") from e


@router.post(
    "/parse-resume",
    response_model=ParseResumeResponse,
    summary="上传并解析简历文件（仅支持 PDF）",
    description="支持上传 PDF 格式的简历，自动提取文本并转换为结构化 JSON。",
)
async def post_parse_resume(file: UploadFile = File(...)) -> ParseResumeResponse:
    try:
        file_content = await file.read()
        file_type = file.content_type or file.filename or ""

        file_type_lower = file_type.lower()
        if not ("pdf" in file_type_lower or file_type_lower.endswith(".pdf")):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"不支持的文件类型: {file_type}\n\n"
                    "目前仅支持 PDF 格式的简历文件。\n"
                    "请将简历转换为 PDF 格式后重新上传。"
                ),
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
        raise HTTPException(status_code=500, detail=f"简历解析失败: {str(e)}") from e


@router.get(
    "/session/{session_id}/report.md",
    response_class=PlainTextResponse,
    summary="下载 Markdown 格式的面试报告",
    description="返回 Markdown 格式的完整面试评估报告，可直接下载为 .md 文件。",
)
def get_session_report_md(session_id: str) -> PlainTextResponse:
    """返回 Markdown 格式的报告，供前端下载。"""
    session = get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")

    qa_list = [(qa.question, qa.answer) for qa in session.qa_history]
    answered = [x for x in qa_list if x[1]]
    if not answered:
        raise HTTPException(status_code=400, detail="没有已回答的问题，无法生成报告。")

    resume_input = session.resume
    if hasattr(resume_input, "model_dump"):
        resume_input = resume_input.model_dump()
    elif hasattr(resume_input, "dict"):
        resume_input = resume_input.dict()

    qa_with_meta: list[dict[str, Any]] = []
    for qa in session.qa_history:
        qa_with_meta.append({
            "question": qa.question,
            "answer": qa.answer,
            "meta": qa.meta or {},
        })

    try:
        result = generate_interview_evaluation(
            session_id=session_id,
            jd=session.jd,
            resume=resume_input,
            qa_items=qa_with_meta,
        )
        md_content = result.get("report_markdown") or "# 暂无报告内容\n"
        return PlainTextResponse(
            content=md_content,
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''interview_report_{session_id}.md"
            },
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成报告失败: {str(e)}") from e
