from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# 先加载 backend/.env（与从哪一级目录启动 uvicorn 无关），再允许当前工作目录覆盖
_backend_dir = Path(__file__).resolve().parent.parent
load_dotenv(_backend_dir / ".env")
load_dotenv()


class Settings:
    """运行时配置（环境变量）。"""

    DEEPSEEK_API_KEY: str | None = os.getenv("DEEPSEEK_API_KEY") or None
    DEEPSEEK_MODEL_ID: str = os.getenv("DEEPSEEK_MODEL_ID", "deepseek-chat")
    POSTGRES_DSN: str | None = os.getenv("POSTGRES_DSN") or None
    DATABASE_URL: str | None = os.getenv("DATABASE_URL") or None


settings = Settings()
