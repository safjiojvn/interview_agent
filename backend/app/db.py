"""兼容入口：请优先使用 app.pg.connection。"""

from app.pg.connection import get_pg_connection

__all__ = ["get_pg_connection"]
