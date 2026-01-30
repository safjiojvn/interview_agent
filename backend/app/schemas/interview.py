"""面试相关 API 的 Pydantic 模型。"""

from typing import Any

from pydantic import BaseModel, Field


# ---------- 简历结构化模型 ----------


class ContactInfo(BaseModel):
    """联系方式"""

    phone: str | None = Field(default=None, description="电话")
    email: str | None = Field(default=None, description="邮箱")
    address: str | None = Field(default=None, description="地址")


class EducationItem(BaseModel):
    """教育经历"""

    school: str = Field(..., description="学校名称")
    major: str = Field(..., description="专业")
    degree: str = Field(..., description="学历（本科/硕士/博士）")
    period: str = Field(..., description="时间（如：2020-2024）")


class ExperienceItem(BaseModel):
    """工作/项目经历"""

    company: str = Field(..., description="公司/项目名称")
    position: str = Field(..., description="职位/角色")
    period: str = Field(..., description="时间")
    description: str = Field(..., description="工作内容/项目描述")


class StructuredResume(BaseModel):
    """结构化的简历 JSON"""

    name: str = Field(default="", description="姓名")
    contact: ContactInfo = Field(default_factory=ContactInfo, description="联系方式")
    education: list[EducationItem] = Field(default_factory=list, description="教育经历")
    experience: list[ExperienceItem] = Field(default_factory=list, description="工作/项目经历")
    skills: list[str] = Field(default_factory=list, description="技能列表")
    summary: str = Field(default="", description="个人简介或自我评价")
    raw_text: str = Field(default="", description="原始文本（保留）")


# ---------- 分析岗位并开场提问 ----------


class AnalyzePositionGreetRequest(BaseModel):
    """分析岗位描述与简历、生成开场问题的请求体。"""

    jd: str = Field(..., description="岗位描述（JD）")
    resume: str | StructuredResume | dict[str, Any] = Field(
        ..., description="候选人简历（支持文本字符串或结构化 JSON）"
    )


class AnalyzePositionGreetResponse(BaseModel):
    """开场问题响应。"""

    question: str = Field(..., description="由 Agent 生成的开场提问")


# ----------分析用户回答及情感识别结果，给出分析报告 ----------


class AnalyzeAnswerReportRequest(BaseModel):
    """分析用户回答并生成分析报告的请求体。"""

    user_answer: str = Field(..., description="用户对该问题的回答内容")
    question_asked: str | None = Field(default=None, description="面试官当时问的问题（可选，便于上下文）")
    emotion_label: str | None = Field(default=None, description="情感识别结果标签（C 提供，如 confident/nervous/neutral）")
    emotion_confidence: float | None = Field(default=None, ge=0.0, le=1.0, description="情感识别置信度（0~1）")
    jd: str | None = Field(default=None, description="岗位描述（可选，便于结合岗位匹配度）")
    resume: str | StructuredResume | dict[str, Any] | None = Field(
        default=None, description="候选人简历（可选，支持文本字符串或结构化 JSON）"
    )


class AnalyzeAnswerReportResponse(BaseModel):
    """分析报告响应。"""

    report: str = Field(..., description="针对用户回答与情感的分析报告全文")


# ---------- 语音识别 / 情感识别（预留接口） ----------


class EmotionResultStub(BaseModel):
    """情感识别结果占位（角色实现后可替换）。"""

    emotion_label: str = Field(default="neutral", description="情感标签")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0, description="置信度")


# ---------- D：追问与压力面（预留接口） ----------


class FollowUpRequest(BaseModel):
    """追问/压力面请求体占位（角色实现后填充）。"""

    session_id: str = Field(..., description="面试会话 ID")
    user_answer: str = Field(..., description="用户回答内容")
    emotion_result: EmotionResultStub | None = Field(default=None, description="情感识别结果（可选）")


class FollowUpResponse(BaseModel):
    """追问/压力面响应占位。"""

    next_question: str = Field(..., description="下一道问题或追问")
    is_pressure_mode: bool = Field(default=False, description="是否为压力面追问")


# ---------- 简历文件上传与解析 ----------


class ParseResumeResponse(BaseModel):
    """简历解析响应"""

    structured_resume: StructuredResume = Field(..., description="结构化的简历 JSON")
    raw_text: str = Field(..., description="从文件中提取的原始文本")


# ---------- 面试会话管理 ----------


class CreateSessionRequest(BaseModel):
    """创建面试会话请求"""

    jd: str = Field(..., description="岗位描述（JD）")
    resume: str | StructuredResume | dict[str, Any] = Field(
        ..., description="候选人简历（支持文本字符串或结构化 JSON）"
    )


class CreateSessionResponse(BaseModel):
    """创建面试会话响应"""

    session_id: str = Field(..., description="会话 ID")
    first_question: str = Field(..., description="第一个问题")


class NextQuestionRequest(BaseModel):
    """获取下一个问题请求"""

    session_id: str = Field(..., description="会话 ID")
    user_answer: str = Field(..., description="用户对上一个问题的回答")
    emotion_label: str | None = Field(default=None, description="情感识别结果标签（可选）")
    emotion_confidence: float | None = Field(
        default=None, ge=0.0, le=1.0, description="情感识别置信度（0~1，可选）"
    )


class NextQuestionResponse(BaseModel):
    """获取下一个问题响应"""

    question: str = Field(..., description="下一个问题")
    question_number: int = Field(..., description="问题序号（第几题）")


class SessionSummaryResponse(BaseModel):
    """会话摘要响应"""

    session_id: str = Field(..., description="会话 ID")
    jd: str = Field(..., description="岗位描述")
    question_count: int = Field(..., description="问题总数")
    created_at: str = Field(..., description="创建时间")
    updated_at: str = Field(..., description="更新时间")
    qa_history: list[dict[str, Any]] = Field(..., description="问答历史")


# ---------- 评估相关模型 ----------


class SingleAnswerEvaluationRequest(BaseModel):
    """单题评估请求"""

    session_id: str = Field(..., description="会话 ID")
    question_number: int = Field(..., ge=1, description="问题序号（从1开始）")
    emotion_analysis: str | None = Field(
        default=None, description="情感分析结果字符串（可选，预留）"
    )


class SingleAnswerEvaluationResponse(BaseModel):
    """单题评估响应"""

    question_number: int = Field(..., description="问题序号")
    question: str = Field(..., description="问题内容")
    answer: str = Field(..., description="回答内容")
    overall_score: float = Field(..., ge=0.0, le=100.0, description="总体评分（0-100）")
    technical_score: float = Field(..., ge=0.0, le=100.0, description="技术维度评分（0-100）")
    expression_score: float = Field(..., ge=0.0, le=100.0, description="表达维度评分（0-100）")
    logic_score: float = Field(..., ge=0.0, le=100.0, description="逻辑维度评分（0-100）")
    communication_score: float = Field(
        ..., ge=0.0, le=100.0, description="沟通维度评分（0-100）"
    )
    improvement_suggestions: str = Field(..., description="AI改进建议")


class ComprehensiveEvaluationRequest(BaseModel):
    """综合评估请求"""

    session_id: str = Field(..., description="会话 ID")


class ComprehensiveEvaluationResponse(BaseModel):
    """综合评估响应"""

    session_id: str = Field(..., description="会话 ID")
    overall_score: float = Field(..., ge=0.0, le=100.0, description="最终总分（所有问题的平均分）")
    overall_assessment: str = Field(..., description="总体评估")
    overall_suggestions: str = Field(..., description="总体建议")
    # 各维度平均分
    technical_score: float = Field(..., ge=0.0, le=100.0, description="技术维度平均分")
    expression_score: float = Field(..., ge=0.0, le=100.0, description="表达维度平均分")
    logic_score: float = Field(..., ge=0.0, le=100.0, description="逻辑维度平均分")
    communication_score: float = Field(..., ge=0.0, le=100.0, description="沟通维度平均分")
    # 每道题的详细评估
    question_evaluations: list[dict[str, Any]] = Field(..., description="每道题的评估结果列表")
