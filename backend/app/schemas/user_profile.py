"""用户画像与面试记录 API 模型。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class UserProfileResponse(BaseModel):
    user_id: str
    phone: str
    display_name: str
    avatar_url: str | None = None
    bio: str | None = None
    weakness_summary: dict[str, Any] = Field(default_factory=dict)
    profile_updated_at: str | None = None


class UserProfileUpdateRequest(BaseModel):
    avatar_url: str | None = Field(default=None, max_length=2048)
    bio: str | None = Field(default=None, max_length=4000)


class InterviewRecordItem(BaseModel):
    id: str
    session_id: str
    interview_mode: str
    jd_excerpt: str | None = None
    status: str
    weak_points: dict[str, Any] | None = None
    summary: dict[str, Any] | None = None
    created_at: str | None = None
    completed_at: str | None = None
    job_id: str | None = None
    duration_seconds: int | None = None
    overall_score: float | None = None


class InterviewRecordListResponse(BaseModel):
    items: list[InterviewRecordItem]
    total_hint: int = Field(description="本页条数")


class JobByStatsItem(BaseModel):
    job_id: str
    job_title: str
    interview_count: int
    completed_duration_seconds_sum: int = Field(
        description="该岗位已结束面试的时长合计（秒）"
    )
    highest_score: float | None = None


class UserInterviewStatsResponse(BaseModel):
    total_sessions: int = Field(description="面试会话条数（含进行中）")
    completed_sessions: int = Field(description="已正常结束场次数")
    full_mode_completed: int
    practice_mode_completed: int
    total_duration_seconds: int = Field(description="已完成面试的时长合计（秒）")
    practice_duration_seconds: int = Field(description="练习模式已完成时长合计（秒）")
    full_duration_seconds: int = Field(description="全真模式已完成时长合计（秒）")
    highest_overall_score: float | None = Field(description="终局评估综合分历史最高")
    by_job: list[JobByStatsItem] = Field(default_factory=list)


class UserJobCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    jd_text: str | None = Field(default=None, max_length=32000)


class UserJobItem(BaseModel):
    id: str
    title: str
    jd_text: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class UserJobListResponse(BaseModel):
    items: list[UserJobItem]
