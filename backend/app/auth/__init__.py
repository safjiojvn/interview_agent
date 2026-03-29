"""认证模块：手机号密码注册登录、JWT、用户持久化。"""

from app.auth.deps import get_current_user
from app.auth.router import router
from app.auth.schemas import LoginRequest, RegisterRequest, TokenResponse, UserPublic

__all__ = [
    "router",
    "get_current_user",
    "LoginRequest",
    "RegisterRequest",
    "TokenResponse",
    "UserPublic",
]
