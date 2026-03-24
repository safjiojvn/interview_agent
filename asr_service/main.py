"""
ASR 服务：录音 → 发送 → faster-whisper 转写 → 返回文字

启动：conda activate asr && python run.py
测试：curl http://localhost:8001/health
"""

import asyncio
import io
import wave
import numpy as np
import threading
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── 模型加载 ───────────────────────────────────────────────────
_model = None
SAMPLE_RATE = 16000
_executor = ThreadPoolExecutor(max_workers=1)


def _load_model():
    """同步加载 faster-whisper 模型（首次下载模型文件）。"""
    global _model
    from faster_whisper import WhisperModel

    # small 模型比 base 精度高很多，模型约 500MB
    _model = WhisperModel("small", device="cpu", compute_type="int8")
    print("[ASR] 模型加载完成: faster-whisper small")


@app.on_event("startup")
async def _startup():
    print("[ASR] 正在加载模型，请稍候（首次下载约 500MB）...")
    await asyncio.to_thread(_load_model)
    print("[ASR] 服务已就绪")


@app.get("/health")
async def health():
    if _model is None:
        return {"ok": False, "msg": "模型加载中"}
    return {"ok": True}


@app.post("/asr/transcribe")
async def transcribe(file: UploadFile = File(...)):
    """
    接收音频，返回转写文字。
    支持 raw pcm_s16le 或 wav，自动识别。
    """
    if _model is None:
        raise HTTPException(status_code=503, detail="模型未加载")

    data = await file.read()
    if len(data) == 0:
        return {"text": ""}

    # 统一转为 float32 归一化音频
    audio_np = _bytes_to_audio(data)

    # 转为 wav 字节流（给 faster-whisper 用）
    buf = io.BytesIO()
    int16 = (np.clip(audio_np, -1, 1) * 32767).astype(np.int16)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(int16.tobytes())
    buf.seek(0)

    # 线程池中推理，不阻塞事件循环
    loop = asyncio.get_event_loop()
    text = await loop.run_in_executor(_executor, _transcribe_sync, buf)
    return {"text": text}


def _bytes_to_audio(data: bytes) -> np.ndarray:
    """自动识别 wav 或 raw pcm，返回 float32 归一化音频。"""
    # 检测 WAV 文件头（"RIFF....WAVE"）
    if len(data) >= 12 and data[:4] == b'RIFF' and data[8:12] == b'WAVE':
        try:
            with wave.open(io.BytesIO(data), "rb") as wf:
                if wf.getnchannels() == 1 and wf.getsampwidth() == 2:
                    frames = wf.readframes(wf.getnframes())
                    return np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
        except Exception:
            pass
    # 兜底：raw pcm_s16le
    return np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0


def _transcribe_sync(buf: io.BytesIO) -> str:
    """在 ThreadPool 中执行推理。"""
    try:
        segments, _ = _model.transcribe(
            buf,
            language="zh",
            beam_size=5,
            vad_filter=True,
        )
        return "".join(seg.text for seg in segments)
    except Exception as e:
        print(f"[ASR] 转写异常: {e}")
        import traceback
        traceback.print_exc()
    return ""
