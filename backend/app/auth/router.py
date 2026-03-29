"""注册、登录、当前用户信息 HTTP 路由。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.deps import get_current_user
from app.auth.repository import create_user, get_user_by_phone
from app.auth.schemas import LoginRequest, RegisterRequest, TokenResponse, UserPublic
from app.auth.security import create_access_token, hash_password, verify_password
from app.config import settings
from app.pg.repositories import profiles

router = APIRouter()


def _auth_store_ok() -> bool:
    return bool(settings.POSTGRES_DSN)


@router.post(
    "/register",
    response_model=TokenResponse,
    summary="注册并返回 JWT",
)
def post_register(body: RegisterRequest) -> TokenResponse:
    if not _auth_store_ok():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="未配置 POSTGRES_DSN，无法注册用户。",
        )

    if not settings.JWT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="未配置 JWT_SECRET，无法签发令牌。",
        )

    pwd_hash = hash_password(body.password)
    uid = create_user(
        phone=body.phone,
        password_hash=pwd_hash,
        display_name=body.display_name,
    )
    if uid is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该手机号已被注册",
        )
    profiles.ensure_profile_row(uid)
    token, expires_in = create_access_token(uid)
    return TokenResponse(access_token=token, expires_in=expires_in)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="登录并返回 JWT",
)
def post_login(body: LoginRequest) -> TokenResponse:
    if not _auth_store_ok():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="未配置 POSTGRES_DSN，无法登录。",
        )

    if not settings.JWT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="未配置 JWT_SECRET，无法签发令牌。",
        )

    user = get_user_by_phone(body.phone)
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="手机号或密码错误",
        )
    token, expires_in = create_access_token(user["id"])
    return TokenResponse(access_token=token, expires_in=expires_in)


@router.get(
    "/me",
    response_model=UserPublic,
    summary="当前登录用户信息",
)
def get_me(user: UserPublic = Depends(get_current_user)) -> UserPublic:
    return user
