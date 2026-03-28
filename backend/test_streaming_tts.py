"""测试流式 TTS API (/stream/v1/tts) 是否能免费使用"""
import json, requests

AK_ID = "LTAI5tA7EYVz9SxDc7KQs8mv"
AK_SECRET = "QLuv60M6iba3AS1WLo1uqj1zQiRH39"
APPKEY = "Ote5YZJO1vhIjzRg"
TOKEN = "643c24f493284bedba804a7ba7e47361"  # 刚才拿到的 token

# 流式 TTS API (streaming/sync)
TTS_URL = "https://nls-gateway-cn-shanghai.aliyuncs.com/stream/v1/tts"

# 先试试 GET 方式
params = {
    "appkey": APPKEY,
    "token": TOKEN,
    "text": "你好",
    "format": "mp3",
    "sample_rate": 16000,
    "voice": "zhixiaoxia",
}

print("=== GET /stream/v1/tts ===")
try:
    resp = requests.get(TTS_URL, params=params, timeout=15)
    ct = resp.headers.get("Content-Type", "")
    print(f"Status: {resp.status_code}, Content-Type: {ct}")
    if "audio" in ct:
        print(f"音频大小: {len(resp.content)} bytes")
    else:
        print(f"响应: {resp.text[:400]}")
except Exception as e:
    print(f"错误: {e}")

# 再试试 POST 方式
payload = {
    "appkey": APPKEY,
    "token": TOKEN,
    "text": "你好",
    "format": "mp3",
    "sample_rate": 16000,
    "voice": "zhixiaoxia",
}

print("\n=== POST /stream/v1/tts ===")
try:
    resp = requests.post(
        TTS_URL,
        json=payload,
        headers={"Content-Type": "application/json"},
        timeout=15,
    )
    ct = resp.headers.get("Content-Type", "")
    print(f"Status: {resp.status_code}, Content-Type: {ct}")
    if "audio" in ct:
        print(f"音频大小: {len(resp.content)} bytes")
    else:
        print(f"响应: {resp.text[:400]}")
except Exception as e:
    print(f"错误: {e}")
