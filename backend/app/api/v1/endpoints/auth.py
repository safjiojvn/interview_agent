from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token, verify_password
from app.crud.user import create_user, get_user_by_phone
from app.db.session import get_async_session
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserPublic

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


@router.post("/register", response_model=UserPublic, summary="注册")
async def register(
    body: RegisterRequest,
    db: AsyncSession = Depends(get_async_session),
) -> UserPublic:
    if not body.phone.isdigit():
        raise HTTPException(status_code=400, detail="手机号格式不正确（必须为11位数字）")

    existing = await get_user_by_phone(db, body.phone)
    if existing:
        raise HTTPException(status_code=409, detail="该手机号已注册")

    user = await create_user(db, phone=body.phone, username=body.username, password=body.password)
    return UserPublic(id=user.id, phone=user.phone, username=user.username)


@router.post("/login", response_model=TokenResponse, summary="登录（返回JWT）")
async def login(
    body: LoginRequest,
    db: AsyncSession = Depends(get_async_session),
) -> TokenResponse:
    user = await get_user_by_phone(db, body.phone)
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="手机号或密码错误")

    token = create_access_token(subject=str(user.id))
    return TokenResponse(access_token=token)


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="Swagger 授权用：OAuth2 Password 换取 JWT",
)
async def token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_async_session),
) -> TokenResponse:
    # OAuth2 标准字段名是 username，这里约定传手机号
    phone = form_data.username
    password = form_data.password

    user = await get_user_by_phone(db, phone)
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="手机号或密码错误")

    access_token = create_access_token(subject=str(user.id))
    return TokenResponse(access_token=access_token)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_async_session),
):
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        sub = payload.get("sub")
        if not sub:
            raise HTTPException(status_code=401, detail="无效 token")
        user_id = int(sub)
    except (JWTError, ValueError):
        raise HTTPException(status_code=401, detail="无效 token")

    from sqlalchemy import select
    from app.models.user import User

    res = await db.execute(select(User).where(User.id == user_id))
    user = res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    return user


@router.get("/me", response_model=UserPublic, summary="获取当前用户信息")
async def me(user=Depends(get_current_user)) -> UserPublic:
    return UserPublic(id=user.id, phone=user.phone, username=user.username)

