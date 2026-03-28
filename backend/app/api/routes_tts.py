"""TTS 语音合成接口：调用阿里云智能语音交互 REST API（流式同步版本）。

文档参考：https://help.aliyun.com/zh/isi/developer-reference/restful-api-3

- Token 通过 AccessKey 动态获取，有效期约 24 小时，过期前自动刷新。
- 流式 TTS API（/stream/v1/tts）支持免费试用。
"""

import uuid
import time

import requests
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

# 阿里云配置
ALIYUN_AK_ID = "LTAI5tA7EYVz9SxDc7KQs8mv"
ALIYUN_AK_SECRET = "QLuv60M6iba3AS1WLo1uqj1zQiRH39"
ALIYUN_APPKEY = "Ote5YZJO1vhIjzRg"
ALIYUN_TTS_URL = "https://nls-gateway-cn-shanghai.aliyuncs.com/stream/v1/tts"

# 缓存的 token
_cached_token: str | None = None
_cached_token_expire: int = 0


# ---------------------------------------------------------------------------
# Token 获取（阿里云 POP 协议 GET 请求，不依赖 SDK）
# 参考：https://help.aliyun.com/zh/isi/getting-started/use-http-or-https-to-obtain-an-access-token
# ---------------------------------------------------------------------------
def _percent_encode(text: str) -> str:
    from urllib.parse import quote_plus

    return quote_plus(text).replace("+", "%20").replace("*", "%2A").replace("%7E", "~")


def _percent_encode_dict(dic: dict) -> str:
    from urllib.parse import urlencode

    keys = sorted(dic.keys())
    encoded = urlencode({k: dic[k] for k in keys})
    return encoded.replace("+", "%20").replace("*", "%2A").replace("%7E", "~")


def _get_token() -> str:
    """获取阿里云 NLS Token（带缓存，过期前自动刷新）。"""
    global _cached_token, _cached_token_expire

    now = int(time.time())
    if _cached_token and _cached_token_expire > now + 60:
        return _cached_token

    try:
        import base64, hashlib, hmac
        import uuid as _uuid

        parameters = {
            "AccessKeyId": ALIYUN_AK_ID,
            "Action": "CreateToken",
            "Format": "JSON",
            "RegionId": "cn-shanghai",
            "SignatureMethod": "HMAC-SHA1",
            "SignatureNonce": str(_uuid.uuid1()),
            "SignatureVersion": "1.0",
            "Timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "Version": "2019-02-28",
        }

        # 规范化请求字符串
        query_string = _percent_encode_dict(parameters)

        # 待签名字符串: GET&%2F&percent_encode(query_string)
        string_to_sign = "GET" + "&" + _percent_encode("/") + "&" + _percent_encode(query_string)

        # 签名: Base64(HMAC-SHA1(AccessKeySecret + "&", stringToSign))
        secreted = hmac.new(
            bytes(ALIYUN_AK_SECRET + "&", encoding="utf-8"),
            bytes(string_to_sign, encoding="utf-8"),
            hashlib.sha1,
        ).digest()
        signature = _percent_encode(base64.b64encode(secreted).decode("utf-8"))

        # GET 请求获取 Token
        full_url = f"http://nls-meta.cn-shanghai.aliyuncs.com/?Signature={signature}&{query_string}"
        resp = requests.get(full_url, timeout=10)

        if resp.status_code != 200:
            raise Exception(f"Token API 返回 {resp.status_code}: {resp.text}")

        data = resp.json()
        token_obj = data.get("Token", {})
        _cached_token = token_obj.get("Id", "")
        _cached_token_expire = token_obj.get("ExpireTime", 0)

        if not _cached_token:
            raise Exception(f"Token API 未返回 Token: {resp.text}")

        return _cached_token

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"获取阿里云 Token 失败: {e}")


# ---------------------------------------------------------------------------
# 发音人映射
# ---------------------------------------------------------------------------
VOICE_MAP = {
    "voice": {
        "voice": "zhixiaoxia",
        "speech_rate": 0,
        "pitch_rate": 0,
    },
    "video": {
        "voice": "zhishuo",
        "speech_rate": -200,
        "pitch_rate": -200,
    },
    "pressure": {
        "voice": "aiya",
        "speech_rate": 200,
        "pitch_rate": 200,
    },
}

router = APIRouter()


@router.api_route(
    "/",
    methods=["POST"],
    summary="TTS 语音合成（阿里云流式同步 API）",
    description="接收文本和面试模式，返回阿里云合成的 MP3 音频流。",
)
async def synthesize_speech(
    text: str = Query(..., description="待合成的文本"),
    mode: str = Query("voice", description="面试模式：voice | video | pressure"),
):
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="text 不能为空")

    text = text.strip()
    if len(text) > 300:
        text = text[:300]

    token = _get_token()
    voice_cfg = VOICE_MAP.get(mode, VOICE_MAP["voice"])

    # 流式 TTS POST 请求
    # 参考：https://help.aliyun.com/zh/isi/developer-reference/restful-api-3
    payload = {
        "appkey": ALIYUN_APPKEY,
        "token": token,
        "text": text,
        "format": "mp3",
        "sample_rate": 16000,
        "voice": voice_cfg["voice"],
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

    # Content-Type 包含 audio 表示成功，否则是 JSON 错误
    if "audio" in content_type:
        return Response(
            content=resp.content,
            media_type="audio/mpeg",
            headers={
                "X-Request-ID": str(uuid.uuid4()),
                "Cache-Control": "no-store",
            },
        )

    # 解析错误
    try:
        err_json = resp.json()
        err_code = err_json.get("error_code", resp.status_code)
        err_msg = err_json.get("message", err_json.get("error_message", resp.text))
    except Exception:
        err_code = resp.status_code
        err_msg = resp.text or f"HTTP {resp.status_code}"

    raise HTTPException(
        status_code=502,
        detail=f"阿里云 TTS 返回错误 [code={err_code}]: {err_msg}",
    )
