"""终局评估 API 响应模型：雷达 0~10，综合分 0~100。"""

from typing import Any

from pydantic import BaseModel, Field


class TechnicalRadar(BaseModel):
    language_core: float = Field(..., ge=0.0, le=10.0, description="语言核心")
    data_structure_algorithm: float = Field(..., ge=0.0, le=10.0, description="数据结构与算法")
    system_design: float = Field(..., ge=0.0, le=10.0, description="系统设计")
    network_concurrency: float = Field(..., ge=0.0, le=10.0, description="网络与并发")
    engineering_tools: float = Field(..., ge=0.0, le=10.0, description="工程与工具")


class NonTechnicalRadar(BaseModel):
    self_awareness: float = Field(..., ge=0.0, le=10.0, description="自我认知")
    learning_ability: float = Field(..., ge=0.0, le=10.0, description="学习能力")
    project_retrospective: float = Field(..., ge=0.0, le=10.0, description="项目复盘")
    teamwork: float = Field(..., ge=0.0, le=10.0, description="团队协作")
    stress_resistance: float = Field(..., ge=0.0, le=10.0, description="抗压能力")


class AbilityAnalysis(BaseModel):
    technical: dict[str, str] = Field(..., description="技术各维度简评")
    non_technical: dict[str, str] = Field(..., description="非技术各维度简评")


class DimensionCommentary(BaseModel):
    technical_overview: str = Field(default="", description="技术维度整体说明")
    non_technical_overview: str = Field(default="", description="非技术维度整体说明")


class InterviewReplaySegment(BaseModel):
    """单次追问复盘（不含主问）；字段与主问结构一致。"""

    question: str = Field(default="", description="追问题干")
    answer: str = Field(default="", description="追问对应的回答原文")
    score: float = Field(default=0.0, ge=0.0, le=100.0, description="该追问回答得分 0~100")
    evaluation: str = Field(default="", description="针对该追问回答的评估")
    improvement: str = Field(default="", description="针对该追问回答的改进意见")

    model_config = {"extra": "ignore"}


class InterviewReplayItem(BaseModel):
    question: str = Field(..., description="主问题题干（不含追问题目）")
    answer: str = Field(..., description="主问题回答原文")
    score: float = Field(..., ge=0.0, le=100.0, description="主问题得分 0~100")
    evaluation: str = Field(default="", description="针对主问题回答的评估")
    improvement: str = Field(default="", description="针对主问题回答的改进意见")
    segments: list[InterviewReplaySegment] | None = Field(
        default=None,
        description="若有追问：仅包含各次追问（追问1、追问2…），不含主问",
    )

    model_config = {"extra": "ignore"}


class FinalSummary(BaseModel):
    total_comment: str = Field(..., description="总体评价")
    comprehensive_suggestions: str = Field(..., description="综合提升建议")


class InterviewEvaluationResponse(BaseModel):
    session_id: str = Field(..., description="会话 ID")
    overall_score: float = Field(..., ge=0.0, le=100.0, description="综合得分 0~100")
    technical_radar: TechnicalRadar = Field(..., description="技术雷达")
    non_technical_radar: NonTechnicalRadar = Field(..., description="非技术雷达")
    ability_analysis: AbilityAnalysis = Field(..., description="各维度简评")
    dimension_commentary: DimensionCommentary = Field(
        default_factory=DimensionCommentary,
        description="技术/非技术维度整体说明",
    )
    interview_replay: list[InterviewReplayItem] = Field(..., description="逐题复盘")
    final_summary: FinalSummary = Field(..., description="总体评价与建议")
    report_markdown: str = Field(
        ...,
        description=(
            "完整报告 Markdown；雷达图不占位为图片，含 HTML 注释占位 "
            "`<!-- interview-agent-radar:technical -->` 与 "
            "`<!-- interview-agent-radar:non_technical -->`，"
            "客户端解析后在该行位置插入根据 technical_radar / non_technical_radar 自绘的图表"
        ),
    )
    jd: str = Field(default="", description="岗位描述副本")
    resume_url: str | None = Field(default=None, description="简历链接（若有）")

    model_config = {"extra": "ignore"}
