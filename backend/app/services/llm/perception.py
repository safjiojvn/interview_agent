"""
Perception Agent：负责对「非语言信号」进行结构化解读。

职责：
- 只收集和处理所有非语言信息（语音情感、表情、姿态、语速等），并转化为统一的结构化数据；
- 不依赖 JD/简历/历史问答等文本上下文，避免越界到“能力判断/提问策略”；
"""

from __future__ import annotations

import json
import os
from typing import TYPE_CHECKING, Any

from dotenv import load_dotenv

if TYPE_CHECKING:
    from agno.agent import Agent  # pragma: no cover
else:
    Agent = Any  # type: ignore[misc,assignment]


_perception_agent: Agent | None = None


def _init_perception_agent() -> Agent | None:
    """初始化 Perception Agent。"""
    global _perception_agent
    if _perception_agent is not None:
        return _perception_agent

    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        return None

    try:
        from agno.agent import Agent  # type: ignore
        from agno.models.deepseek import DeepSeek  # type: ignore
    except Exception:
        return None

    instructions = (
        "你是一个 Perception Agent，负责对面试过程中的非语言信息进行解读。"
        "输入可能包括：语音情感分析结果、表情/姿态识别结果、眼神/注视、语速/停顿信息等。"
        "你需要把这些信号归纳为结构化结论：整体情绪（如平静/紧张/自信）、"
        "投入度（如专注/分心）、压力水平，以及对面试官下一步提问策略的简短建议。"
        "请输出简短的中文总结，不要重复输入原文。"
    )

    try:
        model = DeepSeek(id="deepseek-chat", api_key=api_key, timeout=10)
        _perception_agent = Agent(
            name="PerceptionAgent",
            model=model,
            instructions=instructions,
            tools=[],
        )
        return _perception_agent
    except Exception:
        return None


def get_perception_agent() -> Agent | None:
    """返回 Perception Agent 实例（可能为 None）。"""
    return _init_perception_agent()


def _parse_json_from_response(content: str) -> dict[str, Any]:
    raw = (content or "").strip()
    if raw.startswith("```json"):
        raw = raw[7:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    return raw.strip() and json.loads(raw.strip()) or {}


def analyze_perception_signals(
    *,
    signals: dict[str, Any],
) -> dict[str, Any]:
    """
    分析前端/上游传入的感知信号，输出结构化结果。

    Args:
        signals: 纯非语言信号字典，例如：
            {
              "audio_emotion": {"label": "nervous", "confidence": 0.78},
              "video_emotion": {"label": "neutral", "confidence": 0.6},
              "eye_contact": 0.8,
              "speaking_speed": "fast",
              ...
            }
    """
    base_result: dict[str, Any] = {"raw_signals": signals or {}}

    agent = get_perception_agent()
    if agent is None:
        # 若 Perception Agent 不可用，仅返回原始信号
        return base_result

    # 将 signals 转成可读文本，交给 LLM 做“结构化 JSON 提取”
    lines: list[str] = []
    for key, value in (signals or {}).items():
        lines.append(f"{key}: {value}")
    signals_text = "\n".join(lines) if lines else "（当前未收到任何非语言信号）"

    prompt = f"""你是 Perception Agent，负责在面试中对「非语言信号」做结构化分析。

【本轮非语言信号（由前端/多模态模块汇总）】
{signals_text}

请根据以上信息，输出一个 JSON 对象，严格按照下面的字段格式（不要任何多余文本）：
{{
  "emotion_label": "整体情绪（如 calm/nervous/confident/neutral 等英文标签）",
  "emotion_confidence": 0.0,
  "stress_level": "low/medium/high",
  "engagement_level": "low/medium/high",
  "communication_style": "简要描述沟通风格（如：表达清晰/略显紧张/滔滔不绝但逻辑一般 等）",
  "notable_nonverbal_cues": [
    "列出若干重要的非语言线索（如：语速偏快/语调上扬/长时间停顿/目光接触较少 等）"
  ],
  "risk_flags": [
    "如根据非语言表现可能存在的风险信号（比如：明显回避问题/情绪波动较大），如没有可为空数组"
  ]
}}

要求：
- 仅输出 JSON，本身必须是合法 JSON；
- 不要给出下一题提问建议，也不要评论技术/非技术能力，仅描述非语言表现本身。"""

    try:
        response = agent.run(prompt)
        data = _parse_json_from_response(response.content or "")
        if isinstance(data, dict):
            base_result.update(data)
    except Exception:
        # 解析失败则保留 raw_signals，不抛异常以保证主流程可继续
        pass

    return base_result

