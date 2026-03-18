from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    """
    Minimal runtime settings (env-driven).

    - DATABASE_URL examples:
      - MySQL: mysql+asyncmy://user:pass@host:port/dbname
    """

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "mysql+asyncmy://root:root@localhost:3306/interview_agent",
    )

    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "dev-secret-change-me")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))


settings = Settings()

