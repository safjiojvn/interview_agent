"""面试题目文案规范化：去掉换行、弱化重复问候等。"""

from __future__ import annotations

import re


def normalize_question_text(text: str) -> str:
    """将题目中的换行、多余空白压成单行展示用文案（不出现 \\n）。"""
    if not text:
        return ""
    s = text.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"\n+", " ", s)
    s = re.sub(r"[ \t]+", " ", s).strip()
    return s


def strip_leading_greeting(text: str) -> str:
    """去掉句首「你好/您好」及紧随的短称呼片段，避免非技术环节重复寒暄。"""
    if not text:
        return ""
    s = text.strip()
    for _ in range(3):
        s2 = re.sub(r"^(你好|您好)[，,]?\s*", "", s, count=1, flags=re.UNICODE)
        if s2 == s:
            break
        s = s2.strip()
    return s
