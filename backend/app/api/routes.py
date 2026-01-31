"""面试相关 API 路由：B 核心接口 + C/D 预留接口。"""

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.agent import analyze_answer_and_report, analyze_position_and_greet
from app.core.evaluator import generate_interview_evaluation
from app.core.interview_session import (
    create_interview_session,
    generate_next_question,
    get_session,
    get_session_summary,
)
from app.core.resume_parser import parse_resume_file
from app.schemas.interview import (
    AnalyzeAnswerReportRequest,
    AnalyzeAnswerReportResponse,
    CreateSessionRequest,
    CreateSessionResponse,
    EmotionResultStub,
    FollowUpRequest,
    FollowUpResponse,
    InterviewEvaluationResponse,
    NextQuestionRequest,
    NextQuestionResponse,
    ParseResumeResponse,
    SessionSummaryResponse,
    StructuredResume,
)

interview_router = APIRouter()


# ---------- 面试会话管理（交互式面试流程） ----------


@interview_router.post(
    "/create-session",
    response_model=CreateSessionResponse,
    summary="创建面试会话并获取第一个问题",
    description="根据岗位描述和简历创建面试会话，并生成第一个问题。",
)
def post_create_session(body: CreateSessionRequest) -> CreateSessionResponse:
    """
    创建面试会话并获取第一个问题。
    
    这是交互式面试流程的起点，后续通过 /next-question 接口获取后续问题。
    """
    try:
        # 处理简历：如果是 Pydantic 模型，转换为字典；如果是字符串，直接使用
        resume_input = body.resume
        if hasattr(resume_input, 'model_dump'):
            resume_input = resume_input.model_dump()
        elif hasattr(resume_input, 'dict'):
            resume_input = resume_input.dict()
        
        # 生成第一个问题
        first_question = analyze_position_and_greet(jd=body.jd, resume=resume_input)
        
        # 创建会话（包含第一个问题）
        session_id = create_interview_session(
            jd=body.jd,
            resume=resume_input,
            initial_question=first_question,
        )
        
        return CreateSessionResponse(
            session_id=session_id,
            first_question=first_question,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建会话失败: {str(e)}") from e


@interview_router.post(
    "/next-question",
    response_model=NextQuestionResponse,
    summary="获取下一个问题（基于用户回答）",
	
    description="根据用户对上一个问题的回答，生成下一个问题。这是交互式面试流程的核心接口。",
)
def post_next_question(body: NextQuestionRequest) -> NextQuestionResponse:
    """
    获取下一个问题。
    
    流程：
    1. 用户回答上一个问题
    2. 调用此接口，传入回答内容
    3. Agent 根据回答生成下一个问题
    4. 返回新问题，用户继续回答
    """
    try:
        next_question, interview_ended, end_message = generate_next_question(
            session_id=body.session_id,
            user_answer=body.user_answer,
        )
        
        session_summary = get_session_summary(body.session_id)
        question_number = session_summary.get("question_count", 0)
        
        if interview_ended and end_message:
            return NextQuestionResponse(
                question=end_message,
                question_number=question_number,
                interview_ended=True,
                end_message=end_message,
            )
        return NextQuestionResponse(
            question=next_question or "",
            question_number=question_number,
            interview_ended=False,
            end_message=None,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成问题失败: {str(e)}") from e


@interview_router.get(
    "/session/{session_id}",
    response_model=SessionSummaryResponse,
    summary="获取会话摘要",
    description="获取面试会话的详细信息，包括所有问答历史。",
)
def get_session_info(session_id: str) -> SessionSummaryResponse:
    """获取会话摘要信息"""
    summary = get_session_summary(session_id)
    if not summary:
        raise HTTPException(status_code=404, detail=f"会话不存在: {session_id}")
    
    return SessionSummaryResponse(**summary)


# ---------- 面试评估（仅此接口供前端「查看面试结果」） ----------


@interview_router.get(
    "/session/{session_id}/evaluation",
    response_model=InterviewEvaluationResponse,
    summary="查看面试评估结果",
    description="面试结束后，根据会话 ID 获取完整评估结果：综合得分、技术/非技术雷达图、能力分析、面试复盘、总点评与提升建议。单题评估等逻辑在内部完成，不对外暴露。",
)
def get_session_evaluation(session_id: str) -> InterviewEvaluationResponse:
    """
    查看面试评估结果。
    
    返回：综合得分、技术五维雷达图、非技术五维雷达图、各维度能力分析文字、
    面试复盘（每道题的问题、出题思路、回答摘要、本题得分、优化建议）、总点评与个人提升建议。
    """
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
        result = generate_interview_evaluation(
            session_id=session_id,
            jd=session.jd,
            resume=resume_input,
            qa_list=qa_list,
        )
        return InterviewEvaluationResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成评估失败: {str(e)}") from e


# ---------- 简历文件上传与解析 ----------


@interview_router.post(
    "/parse-resume",
    response_model=ParseResumeResponse,
    summary="上传并解析简历文件（仅支持 PDF）",
    description="支持上传 PDF 格式的简历，自动提取文本并转换为结构化 JSON。",
)
async def post_parse_resume(file: UploadFile = File(...)) -> ParseResumeResponse:
    """
    上传简历文件（仅支持 PDF），解析并返回结构化 JSON。
    
    支持的文件格式：
    - PDF: application/pdf
    """
    try:
        # 读取文件内容
        file_content = await file.read()
        file_type = file.content_type or file.filename or ""
        
        # 验证文件类型（仅支持 PDF）
        file_type_lower = file_type.lower()
        if not ('pdf' in file_type_lower or file_type_lower.endswith('.pdf')):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"不支持的文件类型: {file_type}\n\n"
                    "目前仅支持 PDF 格式的简历文件。\n"
                    "请将简历转换为 PDF 格式后重新上传。"
                )
            )
        
        # 解析文件
        structured_resume_dict = parse_resume_file(file_content, file_type)
        
        # 转换为 Pydantic 模型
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


# ---------- 分析用户回答，给出分析报告 ----------


@interview_router.post(
    "/analyze-answer-report",
    response_model=AnalyzeAnswerReportResponse,
    summary="分析用户回答，给出分析报告",
    description="根据用户回答内容及上下文（原问题、JD、简历），由 Agent 生成结构化分析报告。",
)
def post_analyze_answer_report(body: AnalyzeAnswerReportRequest) -> AnalyzeAnswerReportResponse:
    try:
        # 处理简历：如果是 Pydantic 模型，转换为字典；如果是字符串，直接使用
        resume_input = body.resume
        if resume_input is not None:
            if hasattr(resume_input, 'model_dump'):
                resume_input = resume_input.model_dump()
            elif hasattr(resume_input, 'dict'):
                resume_input = resume_input.dict()
        
        report = analyze_answer_and_report(
            user_answer=body.user_answer,
            question_asked=body.question_asked,
            jd=body.jd,
            resume=resume_input,
        )
        return AnalyzeAnswerReportResponse(report=report)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e


# ---------- 语音识别 / 情感识别（预留） ----------


@interview_router.post(
    "/emotion-stub",
    response_model=EmotionResultStub,
    summary="[预留] 情感识别结果占位",
    description="C 角色实现语音/情感识别后替换此接口。当前返回占位结果。",
)
def post_emotion_stub() -> EmotionResultStub:
    return EmotionResultStub(emotion_label="neutral", confidence=0.0)


# ---------- 追问与压力面（预留） ----------


@interview_router.post(
    "/follow-up",
    response_model=FollowUpResponse,
    summary="[预留] 追问与压力面",
    description="D 角色实现追问与压力面逻辑后，在此接入 RAG 与流程。当前返回占位响应。",
)
def post_follow_up(body: FollowUpRequest) -> FollowUpResponse:
    return FollowUpResponse(
        next_question="[追问接口待 D 实现] 请简要说明你在该项目中的具体贡献。",
        is_pressure_mode=False,
    )
