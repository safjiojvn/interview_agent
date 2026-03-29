from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# 先加载 backend/.env（与从哪一级目录启动 uvicorn 无关）
# override=True：若系统/IDE 里已有空的 JWT_SECRET 等变量，仍以项目 .env 为准
_backend_dir = Path(__file__).resolve().parent.parent
load_dotenv(_backend_dir / ".env", override=True)
load_dotenv()


class Settings:
    """运行时配置（环境变量）。"""

    DEEPSEEK_API_KEY: str | None = os.getenv("DEEPSEEK_API_KEY") or None
    DEEPSEEK_MODEL_ID: str = os.getenv("DEEPSEEK_MODEL_ID", "deepseek-chat")
    POSTGRES_DSN: str | None = os.getenv("POSTGRES_DSN") or None
    DATABASE_URL: str | None = os.getenv("DATABASE_URL") or None

    # JWT：生产环境必须设置强随机 JWT_SECRET
    JWT_SECRET: str = (os.getenv("JWT_SECRET") or "").strip()
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "10080"))  # 默认 7 天
    # 开发时可设为 false，面试接口不校验 Bearer（仍建议本地配置 JWT_SECRET 走完整流程）
    AUTH_REQUIRE_JWT: bool = os.getenv("AUTH_REQUIRE_JWT", "true").lower() in (
        "1",
        "true",
        "yes",
    )


settings = Settings()
