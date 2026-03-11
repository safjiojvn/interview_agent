"""Application API router aggregator."""

from fastapi import APIRouter

from app.api.v1.api import api_router as v1_router

api_router = APIRouter(prefix="/api", tags=["api"])
api_router.include_router(v1_router)

__all__ = ["api_router"]

