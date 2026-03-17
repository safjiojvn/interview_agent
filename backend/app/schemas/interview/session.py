"""Interactive interview session schemas."""

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.interview.resume import StructuredResume


class CreateSessionRequest(BaseModel):
    """创建面试会话请求"""

    jd: str = Field(..., description="岗位描述（JD）")
    resume: str | StructuredResume | dict[str, Any] = Field(
        ..., description="候选人简历（支持文本字符串或结构化 JSON）"
    )
    pressure_mode: Literal["gentle", "normal", "stress"] | None = Field(
        default=None,
        description="会话级压力模式：gentle（温柔）/ normal（正常）/ stress（压力）；为空则使用默认模式 normal",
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
    is_follow_up: bool = Field(default=False, description="是否为追问题（相对上一题的深挖/追问）")
    interview_ended: bool = Field(default=False, description="本场面试是否已结束（如已达问题上限）")
    end_message: str | None = Field(
        default=None, description="面试结束时的提示语，仅当 interview_ended 为 True 时有值"
    )


class SessionSummaryResponse(BaseModel):
    """会话摘要响应"""

    session_id: str = Field(..., description="会话 ID")
    jd: str = Field(..., description="岗位描述")
    question_count: int = Field(..., description="问题总数")
    created_at: str = Field(..., description="创建时间")
    updated_at: str = Field(..., description="更新时间")
    qa_history: list[dict[str, Any]] = Field(..., description="问答历史")

