from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """运行时配置（环境变量）。"""

    DEEPSEEK_API_KEY: str | None = os.getenv("DEEPSEEK_API_KEY") or None
    DEEPSEEK_MODEL_ID: str = os.getenv("DEEPSEEK_MODEL_ID", "deepseek-chat")

    # 若设置，则生成报告时额外写入该目录：`interview_report_{session_id}.md`
    EVAL_REPORT_DIR: str | None = os.getenv("EVAL_REPORT_DIR") or None


settings = Settings()
