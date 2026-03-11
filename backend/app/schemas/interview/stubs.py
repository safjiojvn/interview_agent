"""Stub schemas for future capabilities (emotion, follow-up)."""

from pydantic import BaseModel, Field


class EmotionResultStub(BaseModel):
    """情感识别结果占位（角色实现后可替换）。"""

    emotion_label: str = Field(default="neutral", description="情感标签")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0, description="置信度")


class FollowUpRequest(BaseModel):
    """追问/压力面请求体占位（角色实现后填充）。"""

    session_id: str = Field(..., description="面试会话 ID")
    user_answer: str = Field(..., description="用户回答内容")
    emotion_result: EmotionResultStub | None = Field(default=None, description="情感识别结果（可选）")


class FollowUpResponse(BaseModel):
    """追问/压力面响应占位。"""

    next_question: str = Field(..., description="下一道问题或追问")
    is_pressure_mode: bool = Field(default=False, description="是否为压力面追问")

