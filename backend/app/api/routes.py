"""面试相关 API 路由：B 核心接口 + C/D 预留接口。"""

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.agent import analyze_answer_and_report, analyze_position_and_greet
from app.core.evaluator import (
    evaluate_single_answer,
    generate_comprehensive_report,
)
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
    AnalyzePositionGreetRequest,
    AnalyzePositionGreetResponse,
    ComprehensiveEvaluationRequest,
    ComprehensiveEvaluationResponse,
    CreateSessionRequest,
    CreateSessionResponse,
    EmotionResultStub,
    FollowUpRequest,
    FollowUpResponse,
    NextQuestionRequest,
    NextQuestionResponse,
    ParseResumeResponse,
    SessionSummaryResponse,
    SingleAnswerEvaluationRequest,
    SingleAnswerEvaluationResponse,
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
        next_question = generate_next_question(
            session_id=body.session_id,
            user_answer=body.user_answer,
            emotion_label=body.emotion_label,
            emotion_confidence=body.emotion_confidence,
        )
        
        # 获取会话信息以确定问题序号
        session_summary = get_session_summary(body.session_id)
        question_number = session_summary.get("question_count", 0)
        
        return NextQuestionResponse(
            question=next_question,
            question_number=question_number,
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


# ---------- 评估接口 ----------


@interview_router.post(
    "/evaluate-answer",
    response_model=SingleAnswerEvaluationResponse,
    summary="评估单个问题的回答",
    description="对指定问题的回答进行多维度评估，包括总体、技术、表达、逻辑、沟通五个维度的评分和改进建议。",
)
def post_evaluate_answer(body: SingleAnswerEvaluationRequest) -> SingleAnswerEvaluationResponse:
    """
    评估单个问题的回答。
    
    评估维度：
    - 总体评分：综合所有维度的整体表现
    - 技术维度：技术深度、准确性、项目经验
    - 表达维度：语言表达清晰度、条理性、流畅度
    - 逻辑维度：思维逻辑、问题分析能力、解决方案合理性
    - 沟通维度：沟通能力、理解能力、互动效果
    """
    session = get_session(body.session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"会话不存在: {body.session_id}")
    
    # 检查问题序号是否有效
    if body.question_number < 1 or body.question_number > len(session.qa_history):
        raise HTTPException(
            status_code=400,
            detail=f"问题序号无效。当前会话共有 {len(session.qa_history)} 个问题。",
        )
    
    # 获取指定问题的问答对（索引从0开始）
    qa = session.qa_history[body.question_number - 1]
    
    if not qa.answer:
        raise HTTPException(
            status_code=400, detail=f"问题 {body.question_number} 还没有回答，无法评估。"
        )
    
    try:
        # 处理简历
        resume_input = session.resume
        if hasattr(resume_input, 'model_dump'):
            resume_input = resume_input.model_dump()
        elif hasattr(resume_input, 'dict'):
            resume_input = resume_input.dict()
        
        # 进行评估
        evaluation = evaluate_single_answer(
            question=qa.question,
            answer=qa.answer,
            jd=session.jd,
            resume=resume_input,
            emotion_analysis=body.emotion_analysis or qa.emotion_analysis,
            question_number=body.question_number,
        )
        
        # 保存评估结果到会话
        session.update_qa_evaluation(body.question_number - 1, evaluation)
        
        return SingleAnswerEvaluationResponse(
            question_number=body.question_number,
            question=qa.question,
            answer=qa.answer,
            overall_score=evaluation["overall_score"],
            technical_score=evaluation["technical_score"],
            expression_score=evaluation["expression_score"],
            logic_score=evaluation["logic_score"],
            communication_score=evaluation["communication_score"],
            improvement_suggestions=evaluation["improvement_suggestions"],
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"评估失败: {str(e)}") from e


@interview_router.post(
    "/evaluate-comprehensive",
    response_model=ComprehensiveEvaluationResponse,
    summary="生成综合评估报告",
    description="基于所有已回答的问题，生成综合评估报告，包括最终总分、总体评估、总体建议和每道题的详细评估。",
)
def post_evaluate_comprehensive(
    body: ComprehensiveEvaluationRequest,
) -> ComprehensiveEvaluationResponse:
    """
    生成综合评估报告。
    
    包含：
    - 最终总分：所有问题的平均分
    - 总体评估：对候选人整体表现的综合评价
    - 总体建议：针对候选人的整体改进建议
    - 各维度平均分：技术、表达、逻辑、沟通
    - 每道题的详细评估：包括各项评分和改进建议
    """
    session = get_session(body.session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"会话不存在: {body.session_id}")
    
    # 检查是否有已回答的问题
    answered_qa = [qa for qa in session.qa_history if qa.answer]
    if not answered_qa:
        raise HTTPException(status_code=400, detail="没有已回答的问题，无法生成综合评估。")
    
    # 处理简历
    resume_input = session.resume
    if hasattr(resume_input, 'model_dump'):
        resume_input = resume_input.model_dump()
    elif hasattr(resume_input, 'dict'):
        resume_input = resume_input.dict()
    
    try:
        # 收集所有已回答问题的评估结果
        qa_evaluations = []
        for qa in answered_qa:
            # 获取该问题在原始历史中的索引（用于确定问题序号）
            qa_index = session.qa_history.index(qa)
            question_number = qa_index + 1  # 问题序号从1开始
            
            # 如果已有评估结果，直接使用；否则进行评估
            if qa.evaluation:
                eval_result = qa.evaluation.copy()
                eval_result["question"] = qa.question
                eval_result["answer"] = qa.answer
                eval_result["question_number"] = question_number
            else:
                # 进行评估
                evaluation = evaluate_single_answer(
                    question=qa.question,
                    answer=qa.answer,
                    jd=session.jd,
                    resume=resume_input,
                    emotion_analysis=qa.emotion_analysis,
                    question_number=question_number,
                )
                # 保存评估结果
                session.update_qa_evaluation(qa_index, evaluation)
                
                eval_result = evaluation.copy()
                eval_result["question"] = qa.question
                eval_result["answer"] = qa.answer
                eval_result["question_number"] = question_number
            
            qa_evaluations.append(eval_result)
        
        # 生成综合报告
        comprehensive_report = generate_comprehensive_report(
            session_id=body.session_id,
            jd=session.jd,
            resume=resume_input,
            qa_evaluations=qa_evaluations,
        )
        
        return ComprehensiveEvaluationResponse(
            session_id=body.session_id,
            overall_score=comprehensive_report["overall_score"],
            overall_assessment=comprehensive_report["overall_assessment"],
            overall_suggestions=comprehensive_report["overall_suggestions"],
            technical_score=comprehensive_report["technical_score"],
            expression_score=comprehensive_report["expression_score"],
            logic_score=comprehensive_report["logic_score"],
            communication_score=comprehensive_report["communication_score"],
            question_evaluations=comprehensive_report["question_evaluations"],
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成综合评估失败: {str(e)}") from e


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


# ---------- 分析岗位并开场提问（已实现） ----------


@interview_router.post(
    "/analyze-position-greet",
    response_model=AnalyzePositionGreetResponse,
    summary="分析岗位与简历并生成开场问题",
    description="根据岗位描述（JD）和候选人简历，由 Agno Agent 生成一道开场提问。",
)
def post_analyze_position_greet(body: AnalyzePositionGreetRequest) -> AnalyzePositionGreetResponse:
    try:
        # 处理简历：如果是 Pydantic 模型，转换为字典；如果是字符串，直接使用
        resume_input = body.resume
        if hasattr(resume_input, 'model_dump'):
            resume_input = resume_input.model_dump()
        elif hasattr(resume_input, 'dict'):
            resume_input = resume_input.dict()
        
        question = analyze_position_and_greet(jd=body.jd, resume=resume_input)
        return AnalyzePositionGreetResponse(question=question)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e


# ---------- 分析用户回答及情感识别结果，给出分析报告 ----------


@interview_router.post(
    "/analyze-answer-report",
    response_model=AnalyzeAnswerReportResponse,
    summary="分析用户回答及情感识别结果，给出分析报告",
    description="根据用户回答内容、可选的情感识别结果及上下文（原问题、JD、简历），由 Agent 生成结构化分析报告。",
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
            emotion_label=body.emotion_label,
            emotion_confidence=body.emotion_confidence,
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
