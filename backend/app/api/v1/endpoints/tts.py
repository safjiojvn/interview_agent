"""
TTS 语音合成接口：调用阿里云智能语音交互标准 REST API。
前端传文本和压力模式（gentle/normal/stress），后端代理调用阿里云，返回 MP3 音频二进制。
"""

import uuid
from typing import Literal

import requests
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

# 阿里云智能语音交互配置
ALIYUN_TTS_URL = "https://nls-gateway-cn-shanghai.aliyuncs.com/stream/v1/tts"
ALIYUN_APPKEY = "Ote5YZJO1vhIjzRg"
ALIYUN_TOKEN = "25e455418de448189c7b5a3f9fbc1116"

# 三种压力模式 → 阿里云发音人 + 语调参数（差别拉大）
# gentle：温柔鼓励 → 年轻女声，语速很慢，语调偏低，柔和感
# normal：专业正常 → 成熟女声，正常语速，中性语调
# stress：施压逼问 → 冷峻女声，语速很快，语调偏高，有压迫感
VOICE_MAP: dict[Literal["gentle", "normal", "stress"], dict] = {
    "gentle": {
        "voice": "zhiling",    # 知翎 — 年轻女声，温柔清晰
        "speech_rate": -200,    # 极慢，柔和放松
        "pitch_rate": -200,     # 偏低，温柔感
        "volume": 50,
    },
    "normal": {
        "voice": "zhishu",      # 知书 — 成熟女声，专业沉稳
        "speech_rate": 0,       # 正常语速
        "pitch_rate": 0,        # 正常语调
        "volume": 50,
    },
    "stress": {
        "voice": "zhijian",     # 知凛 — 冷峻女声，严厉施压
        "speech_rate": 200,     # 极快，制造紧迫压迫感
        "pitch_rate": 200,       # 偏高，尖锐压迫感
        "volume": 50,
    },
}

router = APIRouter()


@router.api_route(
    "/tts",
    methods=["POST"],
    summary="TTS 语音合成（阿里云代理）",
    description="接收文本和压力模式，返回阿里云合成的 MP3 音频流。",
)
async def synthesize_speech(
    text: str,
    mode: Literal["gentle", "normal", "stress"] = Query(default="normal", description="压力模式"),
):
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="text 不能为空")

    # 超过 300 字截断（阿里云单次限制）
    text = text.strip()
    if len(text) > 300:
        text = text[:300]

    voice_cfg = VOICE_MAP.get(mode, VOICE_MAP["normal"])

    payload = {
        "appkey": ALIYUN_APPKEY,
        "token": ALIYUN_TOKEN,
        "text": text,
        "voice": voice_cfg["voice"],
        "format": "mp3",
        "sample_rate": 16000,
        "volume": voice_cfg["volume"],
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
