"""当前登录用户：画像、面试历史（数据存 Postgres）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.deps import get_current_user
from app.auth.schemas import UserPublic
from app.pg.repositories import interview_records, profiles, users
from app.pg.repositories import user_jobs as user_jobs_repo
from app.schemas.user_profile import (
    InterviewRecordItem,
    InterviewRecordListResponse,
    JobByStatsItem,
    UserInterviewStatsResponse,
    UserJobCreateRequest,
    UserJobItem,
    UserJobListResponse,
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


@router.get(
    "/stats",
    response_model=UserInterviewStatsResponse,
    summary="面试数据统计（总次数、时长、最高分、按岗位汇总）",
)
def get_interview_stats(user: UserPublic = Depends(get_current_user)) -> UserInterviewStatsResponse:
    raw = interview_records.get_aggregate_stats(user.id)
    by_job = [
        JobByStatsItem(
            job_id=x["job_id"],
            job_title=x.get("job_title") or "",
            interview_count=int(x.get("interview_count") or 0),
            completed_duration_seconds_sum=int(x.get("completed_duration_seconds_sum") or 0),
            highest_score=x.get("highest_score"),
        )
        for x in (raw.get("by_job") or [])
    ]
    return UserInterviewStatsResponse(
        total_sessions=raw["total_sessions"],
        completed_sessions=raw["completed_sessions"],
        full_mode_completed=raw["full_mode_completed"],
        practice_mode_completed=raw["practice_mode_completed"],
        total_duration_seconds=raw["total_duration_seconds"],
        practice_duration_seconds=raw["practice_duration_seconds"],
        full_duration_seconds=raw["full_duration_seconds"],
        highest_overall_score=raw.get("highest_overall_score"),
        by_job=by_job,
    )


@router.post(
    "/jobs",
    response_model=UserJobItem,
    summary="保存目标岗位（用于面试关联与按岗统计）",
)
def create_job(
    body: UserJobCreateRequest,
    user: UserPublic = Depends(get_current_user),
) -> UserJobItem:
    jid = user_jobs_repo.create_user_job(user.id, body.title, body.jd_text)
    if not jid:
        raise HTTPException(status_code=503, detail="无法保存岗位（请检查 Postgres）")
    row = user_jobs_repo.get_user_job(user.id, jid)
    if not row:
        raise HTTPException(status_code=500, detail="创建后读取失败")
    return UserJobItem(
        id=row["id"],
        title=row["title"],
        jd_text=row.get("jd_text"),
        created_at=row.get("created_at"),
        updated_at=row.get("updated_at"),
    )


@router.get(
    "/jobs",
    response_model=UserJobListResponse,
    summary="我的岗位列表",
)
def list_jobs(user: UserPublic = Depends(get_current_user)) -> UserJobListResponse:
    rows = user_jobs_repo.list_user_jobs(user.id)
    return UserJobListResponse(
        items=[
            UserJobItem(
                id=r["id"],
                title=r["title"],
                jd_text=r.get("jd_text"),
                created_at=r.get("created_at"),
                updated_at=r.get("updated_at"),
            )
            for r in rows
        ]
    )
