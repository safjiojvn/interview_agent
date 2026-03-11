"""Answer analysis report schemas."""

from typing import Any

from pydantic import BaseModel, Field

from app.schemas.interview.resume import StructuredResume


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

