"""API 路由模块。"""

from fastapi import APIRouter

from app.api.routes import interview_router

api_router = APIRouter(prefix="/api", tags=["api"])
api_router.include_router(interview_router, prefix="/interview", tags=["interview"])

__all__ = ["api_router"]
