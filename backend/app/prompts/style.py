"""统一的语气/风格控制提示词片段。"""

from __future__ import annotations


def pressure_mode_guidance(mode: str) -> str:
    """返回一段用于控制语气的中文约束文本（可插入到 prompt 中）。

    mode:
    - gentle: 温和、鼓励、减少压迫感
    - normal: 中性专业
    - stress: 更严谨、更追问、更有压迫感（但仍需尊重）
    """
    m = (mode or "normal").lower().strip()
    if m == "gentle":
        return (
            "语气模式：gentle（温和）。"
            "提问要友好、鼓励、给对方思考空间；避免攻击性、否定式措辞；可用“方便的话/可以的话/不着急”等缓冲。"
        )
    if m == "stress":
        return (
            "语气模式：stress（高压）。"
            "提问要更严谨、追问更具体、强调边界与细节；可以指出风险点并要求给出依据。"
            "但必须保持尊重，不得羞辱或人身攻击，不得使用粗鲁词汇。"
        )
    return "语气模式：normal（中性专业）。提问自然、清晰、专业，保持礼貌。"

