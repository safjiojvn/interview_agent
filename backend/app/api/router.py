"""聚合 HTTP 路由：挂载 `/api` 下的子路由。"""

from fastapi import APIRouter

from app.api.routes_interview import router as interview_router

api_router = APIRouter(prefix="/api", tags=["api"])
api_router.include_router(interview_router, prefix="/interview", tags=["interview"])

__all__ = ["api_router"]
