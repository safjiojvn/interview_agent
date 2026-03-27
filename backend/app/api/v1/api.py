"""API v1 router."""

from fastapi import APIRouter

from app.api.v1.endpoints.interview import router as interview_router
from app.api.v1.endpoints.tts import router as tts_router

api_router = APIRouter()
api_router.include_router(interview_router, prefix="/interview", tags=["interview"])
api_router.include_router(tts_router, prefix="/tts", tags=["tts"])

__all__ = ["api_router"]

