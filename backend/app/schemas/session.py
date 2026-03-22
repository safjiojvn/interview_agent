"""会话创建、答题、摘要等请求/响应模型。"""

from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.resume import StructuredResume


class CreateSessionRequest(BaseModel):
    jd: str = Field(..., description="岗位描述（JD）")
    resume: str | StructuredResume | dict[str, Any] = Field(
        ...,
        description="候选人简历（字符串或结构化 JSON）",
    )
    resume_url: str | None = Field(default=None, description="简历链接（展示于报告）")
    pressure_mode: Literal["gentle", "normal", "stress"] | None = Field(
        default=None,
        description="语气模式：gentle / normal / stress，默认 normal",
    )


class CreateSessionResponse(BaseModel):
    session_id: str = Field(..., description="会话 ID")
    first_question: str = Field(..., description="第一题（技术 RAG + 开场）")
    phase: str = Field(..., description="当前环节标识")


class NextQuestionRequest(BaseModel):
    session_id: str = Field(..., description="会话 ID")
    user_answer: str = Field(..., description="对上一题的回答")


class NextQuestionResponse(BaseModel):
    question: str = Field(..., description="下一题或结束提示")
    question_number: int = Field(..., description="当前已累计题目数")
    is_follow_up: bool = Field(default=False, description="是否为追问")
    interview_ended: bool = Field(default=False, description="面试是否结束")
    end_message: str | None = Field(default=None, description="结束语")
    phase: str = Field(default="", description="当前环节")


class SessionSummaryResponse(BaseModel):
    session_id: str = Field(..., description="会话 ID")
    jd: str = Field(..., description="岗位描述")
    resume_url: str | None = Field(default=None, description="简历链接")
    phase: str = Field(..., description="当前环节")
    question_count: int = Field(..., description="问题总数")
    created_at: str = Field(..., description="创建时间")
    updated_at: str = Field(..., description="更新时间")
    qa_history: list[dict[str, Any]] = Field(..., description="问答与异步评估")
