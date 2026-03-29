"""FastAPI 依赖：当前登录用户（JWT）。"""

from __future__ import annotations

from jose import JWTError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.repository import get_user_by_id
from app.auth.schemas import UserPublic
from app.auth.security import decode_access_token
from app.config import settings

security = HTTPBearer(auto_error=False)


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(security),
) -> UserPublic:
    if not settings.AUTH_REQUIRE_JWT:
        return UserPublic(id="dev", phone="13800000000", display_name="Dev")

    if creds is None or creds.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未提供访问令牌",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not settings.JWT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="服务端未配置 JWT_SECRET，无法校验令牌",
        )
    try:
        payload = decode_access_token(creds.credentials)
        sub = payload.get("sub")
        if not sub or not isinstance(sub, str):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="令牌无效",
            )
        user = get_user_by_id(sub)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户不存在或已删除",
            )
        return UserPublic(
            id=user["id"],
            phone=user["phone"],
            display_name=user.get("display_name") or "",
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="令牌无效或已过期",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
