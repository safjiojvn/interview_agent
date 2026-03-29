"""当前登录用户：画像、面试历史（数据存 Postgres）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.deps import get_current_user
from app.auth.schemas import UserPublic
from app.pg.repositories import interview_records, profiles, users
from app.schemas.user_profile import (
    InterviewRecordItem,
    InterviewRecordListResponse,
    UserProfileResponse,
    UserProfileUpdateRequest,
)

router = APIRouter()


def _profile_response(user: UserPublic) -> UserProfileResponse:
    row = users.get_user_by_id(user.id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    prof = profiles.get_profile(user.id)
    ws = (prof or {}).get("weakness_summary") or {}
    return UserProfileResponse(
        user_id=user.id,
        phone=row["phone"],
        display_name=row.get("display_name") or "",
        avatar_url=(prof or {}).get("avatar_url"),
        bio=(prof or {}).get("bio"),
        weakness_summary=ws if isinstance(ws, dict) else {},
        profile_updated_at=(prof or {}).get("updated_at"),
    )


@router.get(
    "/profile",
    response_model=UserProfileResponse,
    summary="当前用户画像（含薄弱维度摘要）",
)
def get_my_profile(user: UserPublic = Depends(get_current_user)) -> UserProfileResponse:
    return _profile_response(user)


@router.put(
    "/profile",
    response_model=UserProfileResponse,
    summary="更新头像链接与个人简介",
)
def put_my_profile(
    body: UserProfileUpdateRequest,
    user: UserPublic = Depends(get_current_user),
) -> UserProfileResponse:
    if body.avatar_url is None and body.bio is None:
        raise HTTPException(status_code=400, detail="无更新字段")
    profiles.update_profile(
        user.id,
        avatar_url=body.avatar_url,
        bio=body.bio,
    )
    return _profile_response(user)


@router.get(
    "/interviews",
    response_model=InterviewRecordListResponse,
    summary="我的面试记录（用于前端展示历史与薄弱点来源）",
)
def list_my_interviews(
    limit: int = 20,
    offset: int = 0,
    user: UserPublic = Depends(get_current_user),
) -> InterviewRecordListResponse:
    items = interview_records.list_interview_records(
        user.id,
        limit=min(max(limit, 1), 100),
        offset=max(offset, 0),
    )
    return InterviewRecordListResponse(
        items=[InterviewRecordItem(**x) for x in items],
        total_hint=len(items),
    )
