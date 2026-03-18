"""API v1 router."""

from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.interview import router as interview_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(interview_router, prefix="/interview", tags=["interview"])

__all__ = ["api_router"]

