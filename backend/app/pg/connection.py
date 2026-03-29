"""Postgres 连接（单点配置）。"""

from __future__ import annotations

import logging
from typing import Any

from app.config import settings

logger = logging.getLogger(__name__)


def get_pg_connection() -> Any | None:
    if not settings.POSTGRES_DSN:
        return None
    try:
        import psycopg  # type: ignore

        return psycopg.connect(settings.POSTGRES_DSN)
    except Exception as e:
        logger.warning("Postgres 不可用: %s", e)
        return None
