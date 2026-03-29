"""
FastAPI 应用入口：双面试官（技术 + 非技术）模拟面试后端。
"""

from contextlib import asynccontextmanager
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

_backend_root = Path(__file__).resolve().parent.parent
load_dotenv(_backend_root / ".env", override=True)

from app.api import api_router
from app.services.behavioral_agent import get_behavioral_agent
from app.services.persistence import init_persistence
from app.services.report_radar_charts import cleanup_expired_report_assets
from app.services.technical_agent import get_technical_agent


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_persistence()
    ttl_raw = os.getenv("REPORT_ASSETS_TTL_SECONDS", "86400")
    try:
        ttl_seconds = max(int(ttl_raw), 1)
    except Exception:
        ttl_seconds = 86400
    cleanup_expired_report_assets(ttl_seconds=ttl_seconds)
    _ = get_technical_agent()
    _ = get_behavioral_agent()
    yield


app = FastAPI(
    title="模拟面试 AI Agent API",
    description="技术面试官与非技术面试官串行；RAG 题从数据库检索；终局 Markdown 评估报告。",
    version="2.0.0",
    lifespan=lifespan,
)

app.include_router(api_router)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源，生产环境需要指定具体前端地址
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "service": "interview-agent",
        "docs": "/docs",
        "openapi": "/openapi.json",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "technical_agent_ready": get_technical_agent() is not None,
        "behavioral_agent_ready": get_behavioral_agent() is not None,
    }
