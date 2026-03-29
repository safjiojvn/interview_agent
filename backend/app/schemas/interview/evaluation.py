"""Interview evaluation result schemas."""

from pydantic import BaseModel, Field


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
    project_retrospective: float = Field(..., ge=0.0, le=100.0, description="项目复盘能力")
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
        description="非技术各维度评价，key 同 NonTechnicalRadar 字段名：self_awareness, learning_ability, project_retrospective, teamwork, stress_resistance",
    )


class DimensionCommentary(BaseModel):
    """能力维度总评"""

    technical_overview: str = Field(..., description="技术能力总体评价")
    non_technical_overview: str = Field(..., description="非技术能力总体评价")


class InterviewReplayItem(BaseModel):
    """面试复盘单条：问题、出题思路、回答摘要、本题得分、优化建议"""

    question: str = Field(..., description="问题描述")
    question_intent: str = Field(..., description="出题思路")
    answer_summary: str = Field(..., description="用户回答摘要")
    score: float = Field(..., ge=0.0, le=100.0, description="本题得分")
    improvement_suggestion: str = Field(..., description="优化建议")
    evaluation: str = Field(default="", description="本题详细评价")
    optimization_note: str = Field(default="", description="优化备注")


class FinalSummary(BaseModel):
    """总点评与个人提升建议"""

    total_comment: str = Field(..., description="整个面试的总点评")
    improvement_suggestions: str = Field(..., description="个人提升建议")


class InterviewEvaluationResponse(BaseModel):
    """面试评估结果（查看面试结果接口返回）"""

    session_id: str = Field(..., description="会话 ID")
    question_count: int = Field(default=0, description="问题总数")
    overall_score: float = Field(..., ge=0.0, le=100.0, description="综合得分")
    technical_radar: TechnicalRadar = Field(..., description="技术层面雷达图五维度")
    non_technical_radar: NonTechnicalRadar = Field(..., description="非技术层面雷达图五维度")
    ability_analysis: AbilityAnalysis = Field(..., description="技术/非技术各维度能力分析文字")
    interview_replay: list[InterviewReplayItem] = Field(
        ..., description="面试复盘：每道题的问题、出题思路、回答摘要、得分、优化建议"
    )
    final_summary: FinalSummary = Field(..., description="总点评与个人提升建议")
    dimension_commentary: DimensionCommentary = Field(..., description="能力维度总评")
    report_markdown: str = Field(default="", description="Markdown 格式的完整报告，可供下载")
    jd: str = Field(default="", description="岗位描述")
    resume_url: str = Field(default="", description="简历 URL")

