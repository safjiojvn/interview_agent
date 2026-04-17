"""
FastAPI 应用入口：模拟面试 AI Agent 后端服务。
"""
from contextlib import asynccontextmanager# 异步上下文管理器，用于管理应用生命周期

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.api import api_router  # 从应用路由模块导入所有API路由
from app.services.llm.interviewer import get_interview_agent

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时预热 Agent（可选）。"""
    _ = get_interview_agent()
    yield
    # 关闭时可做清理
    pass


app = FastAPI(
    title="模拟面试 AI Agent API",
    description="针对应届毕业生互联网行业的模拟面试 Agent 后端，分析岗位与简历、开场提问；预留 （语音/情感）、（追问/压力面）接口。",
    version="0.1.0",
    lifespan=lifespan,
)

# 允许前端跨域请求（解决 OPTIONS 405/400 与 CORS）
# 模拟器访问宿主机时 Origin 可能是 10.0.2.2:5173；Capacitor 打包后可能是 capacitor://localhost
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://10.0.2.2:5173",
        "capacitor://localhost",
        "http://localhost",
        "http://172.20.10.5",
        "http://172.20.10.5:5173",
        "http://172.20.10.2",
        "http://172.20.10.3",
        "http://10.0.2.2",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/")
def root():
    """健康检查与文档入口。"""
    return {
        "service": "interview-agent-proto",
        "docs": "/docs",
        "openapi": "/openapi.json",
        "health": "/health",
    }


@app.get("/health")
def health():
    """健康检查。"""
    agent = get_interview_agent()
    return {
        "status": "ok",
        "agent_ready": agent is not None,
    }

