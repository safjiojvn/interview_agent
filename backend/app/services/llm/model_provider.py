"""
大模型（Agno + DeepSeek）统一入口。

各 Director / Interviewer / Evaluator / Perception / ResumeParser 等模块
只应通过本模块创建 DeepSeek 模型实例，避免在多处重复写 model id、api_key 与环境变量逻辑。
"""

from __future__ import annotations

from typing import Any

from app.core.config import settings

# 供 RuntimeError / HTTP 提示等复用
LLM_NOT_CONFIGURED_HINT = (
    "请配置环境变量 DEEPSEEK_API_KEY（可选 DEEPSEEK_MODEL_ID，默认 deepseek-chat），"
    "并确保已安装 Agno 且可正常加载。"
)


def try_create_deepseek_model() -> Any | None:
    """
    尝试构造 Agno 的 DeepSeek 模型实例。

    - 未配置 API Key 或依赖不可用时返回 None。
    - 不在此处做进程级单例；各 Agent 仍可在各自模块内缓存 Agent 实例。
    """
    if not settings.DEEPSEEK_API_KEY:
        return None
    try:
        from agno.models.deepseek import DeepSeek  # type: ignore[import-untyped]

        return DeepSeek(id=settings.DEEPSEEK_MODEL_ID, api_key=settings.DEEPSEEK_API_KEY)
    except Exception:
        return None
