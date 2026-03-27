"""
TTS 语音合成接口：调用阿里云智能语音交互标准 REST API。
前端直接传文本和模式（voice/video/pressure），后端代理调用阿里云，
返回 MP3 音频二进制给前端播放。
"""

import uuid
from typing import Literal

import requests
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

# 阿里云智能语音交互配置
ALIYUN_TTS_URL = "https://nls-gateway-cn-shanghai.aliyuncs.com/stream/v1/tts"
ALIYUN_APPKEY = "Ote5YZJO1vhIjzRg"
ALIYUN_TOKEN = "847e2cabaace40b6be9d7eb242cb62f9"

# 面试模式 → 阿里云发音人映射
# 常规面试：友好女声；视频面试：沉稳女声；压力面试：冷峻女声
VOICE_MAP: dict[Literal["voice", "video", "pressure"], dict] = {
    "voice": {
        "voice": "zhiling",   # 知翎 — 年轻女声，温柔清晰
        "speech_rate": 0,     # 正常语速
        "pitch_rate": 0,      # 正常语调
    },
    "video": {
        "voice": "zhishu",    # 知书 — 成熟女声，沉稳专业
        "speech_rate": -50,   # 稍慢，专业感
        "pitch_rate": -50,    # 偏低，稳重
    },
    "pressure": {
        "voice": "zhijian",   # 知简 / 知凛 — 冷峻施压
        "speech_rate": 100,  # 偏快，制造压迫感
        "pitch_rate": 100,   # 偏高，尖锐
    },
}

router = APIRouter()


@router.api_route(
    "/tts",
    methods=["POST"],
    summary="TTS 语音合成（阿里云代理）",
    description="接收文本和面试模式，返回阿里云合成的 MP3 音频流。",
)
async def synthesize_speech(text: str, mode: Literal["voice", "video", "pressure"] = "voice"):
    """
    参数通过 URL 查询字符串传入（GET 时）或 JSON body（POST 时）。
    返回 audio/mpeg 音频流。
    """
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="text 不能为空")

    # 超过 300 字截断（阿里云单次限制）
    text = text.strip()
    if len(text) > 300:
        text = text[:300]

    voice_cfg = VOICE_MAP.get(mode, VOICE_MAP["voice"])

    payload = {
        "appkey": ALIYUN_APPKEY,
        "token": ALIYUN_TOKEN,
        "text": text,
        "voice": voice_cfg["voice"],
        "format": "mp3",
        "sample_rate": 16000,
        "volume": 50,
        "speech_rate": voice_cfg["speech_rate"],
        "pitch_rate": voice_cfg["pitch_rate"],
    }

    try:
        resp = requests.post(
            ALIYUN_TTS_URL,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30,
        )
    except requests.exceptions.Timeout:
        raise HTTPException(status_code=504, detail="阿里云 TTS 请求超时，请稍后重试")
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=502, detail=f"调用阿里云 TTS 失败: {e}")

    content_type = resp.headers.get("Content-Type", "")

    # 成功：返回音频流
    if "audio" in content_type or resp.status_code == 200:
        return Response(
            content=resp.content,
            media_type="audio/mpeg",
            headers={
                "X-Request-ID": str(uuid.uuid4()),
                "Cache-Control": "no-store",
            },
        )

    # 失败：解析错误信息
    try:
        err_json = resp.json()
        err_msg = err_json.get("error_message") or err_json.get("message") or resp.text
    except Exception:
        err_msg = resp.text or f"HTTP {resp.status_code}"

    raise HTTPException(
        status_code=502,
        detail=f"阿里云 TTS 返回错误 [{resp.status_code}]: {err_msg}",
    )
