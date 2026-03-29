"""认证请求/响应模型（手机号 + 密码）。"""

from __future__ import annotations

import re

from pydantic import BaseModel, Field, field_validator

_CN_MOBILE = re.compile(r"^1[3-9]\d{9}$")


def _normalize_cn_mobile(v: str) -> str:
    digits = "".join(c for c in v if c.isdigit())
    if not _CN_MOBILE.match(digits):
        raise ValueError("请输入有效的中国大陆 11 位手机号")
    return digits


class RegisterRequest(BaseModel):
    phone: str = Field(..., min_length=11, max_length=20, description="11 位手机号，可含空格或横线")
    password: str = Field(min_length=6, max_length=128)
    display_name: str = Field(default="", max_length=128)

    @field_validator("phone")
    @classmethod
    def phone_ok(cls, v: str) -> str:
        return _normalize_cn_mobile(v)


class LoginRequest(BaseModel):
    phone: str = Field(..., min_length=11, max_length=20)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("phone")
    @classmethod
    def phone_ok(cls, v: str) -> str:
        return _normalize_cn_mobile(v)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserPublic(BaseModel):
    id: str
    phone: str
    display_name: str
