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


class InterviewRecordListResponse(BaseModel):
    items: list[InterviewRecordItem]
    total_hint: int = Field(description="本页条数")
