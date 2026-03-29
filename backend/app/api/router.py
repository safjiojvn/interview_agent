"""聚合 HTTP 路由：挂载 `/api` 下的子路由。"""

from fastapi import APIRouter

from app.auth.router import router as auth_router
from app.api.routes_interview import router as interview_router
from app.api.routes_tts import router as tts_router
from app.api.routes_user import router as user_router

api_router = APIRouter(prefix="/api", tags=["api"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(user_router, prefix="/user", tags=["user"])
api_router.include_router(interview_router, prefix="/interview", tags=["interview"])
api_router.include_router(tts_router, prefix="/tts", tags=["tts"])

__all__ = ["api_router"]
