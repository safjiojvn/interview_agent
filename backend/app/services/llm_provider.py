"""Agno + DeepSeek 模型构造；全局仅此一处读取 API Key / model id。"""

from __future__ import annotations

from typing import Any

from app.config import settings

LLM_NOT_CONFIGURED_HINT = (
    "请配置环境变量 DEEPSEEK_API_KEY（可选 DEEPSEEK_MODEL_ID，默认 deepseek-chat），"
    "并确保已安装 Agno 且可正常加载。"
)


def try_create_deepseek_model() -> Any | None:
    if not settings.DEEPSEEK_API_KEY:
        return None
    try:
        from agno.models.deepseek import DeepSeek  # type: ignore[import-untyped]

        return DeepSeek(id=settings.DEEPSEEK_MODEL_ID, api_key=settings.DEEPSEEK_API_KEY)
    except Exception:
        return None
