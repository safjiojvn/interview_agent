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
    label: str = Field(default="", description="展示用标签，如 主问、追问 1")
    role: str = Field(default="", description="main 或 follow_up")
    question: str = Field(default="", description="该段题干")
    answer: str = Field(default="", description="该段回答")
    score: float = Field(default=0.0, ge=0.0, le=100.0, description="该段得分 0~100")
    evaluation: str = Field(default="", description="该段评估要点")
    improvement: str = Field(default="", description="该段优化建议")
    evidence: str = Field(default="", description="该段终局评估依据")
    dimension_scores: dict[str, Any] = Field(default_factory=dict, description="该段维度得分 0~10")


class InterviewReplayItem(BaseModel):
    question: str = Field(..., description="题目（含追问时为主问+追问拼接，便于兼容）")
    answer: str = Field(..., description="候选人回答全文（含追问时为多段拼接）")
    score: float = Field(..., ge=0.0, le=100.0, description="本题得分（多段时为各段均分）")
    evaluation: str = Field(default="", description="评估要点/简评（无分段时有效）")
    improvement: str = Field(default="", description="优化建议（无分段时有效）")
    segments: list[InterviewReplaySegment] | None = Field(
        default=None,
        description="主问与追问分段复盘；存在时以分段为准展示",
    )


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
