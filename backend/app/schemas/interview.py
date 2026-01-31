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


# ---------- 分析用户回答，给出分析报告 ----------


class AnalyzeAnswerReportRequest(BaseModel):
    """分析用户回答并生成分析报告的请求体。"""

    user_answer: str = Field(..., description="用户对该问题的回答内容")
    question_asked: str | None = Field(default=None, description="面试官当时问的问题（可选，便于上下文）")
    jd: str | None = Field(default=None, description="岗位描述（可选，便于结合岗位匹配度）")
    resume: str | StructuredResume | dict[str, Any] | None = Field(
        default=None, description="候选人简历（可选，支持文本字符串或结构化 JSON）"
    )


class AnalyzeAnswerReportResponse(BaseModel):
    """分析报告响应。"""

    report: str = Field(..., description="针对用户回答的分析报告全文")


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
    user_answer: str = Field(..., description="用户对上一个问题/开场表述的回答")


class NextQuestionResponse(BaseModel):
    """获取下一个问题响应"""

    question: str = Field(..., description="下一个问题或结束语（当 interview_ended 为 True 时为结束语）")
    question_number: int = Field(..., description="问题序号（第几题）")
    interview_ended: bool = Field(default=False, description="本场面试是否已结束（如已达问题上限）")
    end_message: str | None = Field(default=None, description="面试结束时的提示语，仅当 interview_ended 为 True 时有值")


class SessionSummaryResponse(BaseModel):
    """会话摘要响应"""

    session_id: str = Field(..., description="会话 ID")
    jd: str = Field(..., description="岗位描述")
    question_count: int = Field(..., description="问题总数")
    created_at: str = Field(..., description="创建时间")
    updated_at: str = Field(..., description="更新时间")
    qa_history: list[dict[str, Any]] = Field(..., description="问答历史")


# ---------- 面试评估结果（前端「查看面试结果」唯一使用） ----------


class TechnicalRadar(BaseModel):
    """技术层面雷达图，五维度 0-100"""

    language_core: float = Field(..., ge=0.0, le=100.0, description="语言核心功底（如 C++/Java 等）")
    data_structure_algorithm: float = Field(..., ge=0.0, le=100.0, description="数据结构与算法")
    system_design: float = Field(..., ge=0.0, le=100.0, description="系统设计与架构")
    network_concurrency: float = Field(..., ge=0.0, le=100.0, description="网络编程与并发")
    engineering_tools: float = Field(..., ge=0.0, le=100.0, description="工程实践与工具链")


class NonTechnicalRadar(BaseModel):
    """非技术层面雷达图，五维度 0-100"""

    self_awareness: float = Field(..., ge=0.0, le=100.0, description="自我认知")
    learning_ability: float = Field(..., ge=0.0, le=100.0, description="学习能力")
    career_professionalism: float = Field(..., ge=0.0, le=100.0, description="职业规划与职业素养")
    teamwork: float = Field(..., ge=0.0, le=100.0, description="团队协作能力")
    stress_resistance: float = Field(..., ge=0.0, le=100.0, description="抗压能力")


class AbilityAnalysis(BaseModel):
    """能力分析文字：技术与非技术各维度一段评价"""

    technical: dict[str, str] = Field(
        ...,
        description="技术各维度评价，key 同 TechnicalRadar 字段名：language_core, data_structure_algorithm, system_design, network_concurrency, engineering_tools",
    )
    non_technical: dict[str, str] = Field(
        ...,
        description="非技术各维度评价，key 同 NonTechnicalRadar 字段名：self_awareness, learning_ability, career_professionalism, teamwork, stress_resistance",
    )


class InterviewReplayItem(BaseModel):
    """面试复盘单条：问题、出题思路、回答摘要、本题得分、优化建议"""

    question: str = Field(..., description="问题描述")
    question_intent: str = Field(..., description="出题思路")
    answer_summary: str = Field(..., description="用户回答摘要")
    score: float = Field(..., ge=0.0, le=100.0, description="本题得分")
    improvement_suggestion: str = Field(..., description="优化建议")


class FinalSummary(BaseModel):
    """总点评与个人提升建议"""

    total_comment: str = Field(..., description="整个面试的总点评")
    improvement_suggestions: str = Field(..., description="个人提升建议")


class InterviewEvaluationResponse(BaseModel):
    """面试评估结果（查看面试结果接口返回）"""

    session_id: str = Field(..., description="会话 ID")
    overall_score: float = Field(..., ge=0.0, le=100.0, description="综合得分")
    technical_radar: TechnicalRadar = Field(..., description="技术层面雷达图五维度")
    non_technical_radar: NonTechnicalRadar = Field(..., description="非技术层面雷达图五维度")
    ability_analysis: AbilityAnalysis = Field(..., description="技术/非技术各维度能力分析文字")
    interview_replay: list[InterviewReplayItem] = Field(..., description="面试复盘：每道题的问题、出题思路、回答摘要、得分、优化建议")
    final_summary: FinalSummary = Field(..., description="总点评与个人提升建议")
