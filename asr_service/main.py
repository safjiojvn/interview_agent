import asyncio
import time
import uuid
from dataclasses import dataclass, field
from typing import Dict, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


app = FastAPI()

# 允许前端（Vite 开发服务器、Capacitor）跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "capacitor://localhost",
        "http://localhost",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EmotionRequest(BaseModel):
    text: str
    audio_session_id: str | None = None


# NOTE: We keep this lazy-loaded so the server can start even if the model takes time.
_asr_model = None
_asr_lock = asyncio.Lock()


async def get_asr_model():
    global _asr_model
    if _asr_model is not None:
        return _asr_model

    async with _asr_lock:
        if _asr_model is not None:
            return _asr_model

        try:
            from funasr import AutoModel
        except Exception as e:  # pragma: no cover
            raise RuntimeError(f"Failed to import FunASR. Is funasr installed? {e}")

        # A lightweight default ASR model. You can change this later.
        # When the model is not present locally, FunASR will download it.
        device = "cpu"  # default to CPU for maximum compatibility on Windows
        _asr_model = AutoModel(model="paraformer-zh", device=device, disable_update=True)
        return _asr_model


SAMPLE_RATE = 16000
SAMPLE_WIDTH_BYTES = 2  # pcm_s16le
CHANNELS = 1

SESSION_TTL_SECONDS = 10
CLEANUP_INTERVAL_SECONDS = 2


@dataclass
class AudioSession:
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    chunks: Dict[int, bytes] = field(default_factory=dict)

    def touch(self) -> None:
        self.updated_at = time.time()

    def put_chunk(self, seq: int, data: bytes) -> None:
        self.chunks[seq] = data
        self.touch()

    def assemble_contiguous(self) -> bytes:
        if not self.chunks:
            return b""
        out = bytearray()
        seq = 0
        while seq in self.chunks:
            out.extend(self.chunks[seq])
            seq += 1
        return bytes(out)


_sessions: Dict[str, AudioSession] = {}
_sessions_lock = asyncio.Lock()


async def cleanup_loop() -> None:
    while True:
        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)
        now = time.time()
        async with _sessions_lock:
            expired = [sid for sid, s in _sessions.items() if now - s.updated_at > SESSION_TTL_SECONDS]
            for sid in expired:
                _sessions.pop(sid, None)


@app.on_event("startup")
async def _startup() -> None:
    asyncio.create_task(cleanup_loop())


def _parse_bool(v: str) -> bool:
    if isinstance(v, bool):
        return v
    if v is None:
        return False
    s = str(v).strip().lower()
    return s in {"1", "true", "t", "yes", "y"}


async def _recognize_pcm(pcm_bytes: bytes) -> str:
    if not pcm_bytes:
        return ""

    model = await get_asr_model()

    # FunASR supports raw PCM bytes via `input=` in many setups.
    # If this fails on your machine/model, we can switch to writing a temp wav and passing the path.
    try:
        res = model.generate(
            input=pcm_bytes,
            data_type="sound",
            sample_rate=SAMPLE_RATE,
        )
    except TypeError:
        # Compatibility fallback for older FunASR versions
        res = model.generate(
            input=pcm_bytes,
            data_type="sound",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ASR inference failed: {e}")

    # Typical returns: list[dict] with 'text'
    def _normalize_text(t: str) -> str:
        # FunASR Chinese ASR often returns tokens separated by spaces.
        # For demo/UX, we remove whitespace.
        return (t or "").replace(" ", "").strip()

    try:
        if isinstance(res, list) and res:
            item = res[0]
            if isinstance(item, dict) and "text" in item:
                return _normalize_text(item["text"])
        if isinstance(res, dict) and "text" in res:
            return _normalize_text(res["text"])
    except Exception:
        pass

    return _normalize_text(str(res))


@app.get("/health")
async def health():
    return {"ok": True}


@app.post("/asr/chunk")
async def asr_chunk(
    file: UploadFile = File(...),
    session_id: Optional[str] = Form(None),
    seq: int = Form(...),
    is_last: str = Form("false"),
):
    if session_id is None or not str(session_id).strip():
        session_id = str(uuid.uuid4())

    try:
        seq_i = int(seq)
    except Exception:
        raise HTTPException(status_code=400, detail="seq must be int")

    last = _parse_bool(is_last)
    data = await file.read()

    async with _sessions_lock:
        sess = _sessions.get(session_id)
        if sess is None:
            sess = AudioSession()
            _sessions[session_id] = sess
        sess.put_chunk(seq_i, data)
        pcm = sess.assemble_contiguous()

    partial_text = await _recognize_pcm(pcm)

    final_text = None
    if last:
        final_text = partial_text
        async with _sessions_lock:
            _sessions.pop(session_id, None)

    return {
        "audio_session_id": session_id,
        "seq": seq_i,
        "is_last": last,
        "partial_text": None if last else partial_text,
        "final_text": final_text,
    }


@app.post("/asr/transcribe")
async def asr_transcribe(file: UploadFile = File(...)):
    data = await file.read()
    text = await _recognize_pcm(data)
    return {"text": text}


@app.post("/emotion/analyze")
async def emotion_analyze(req: EmotionRequest):
    # Fake emotion analysis for demo integration.
    # B can pass emotion_label/emotion_confidence to influence question generation.
    text = (req.text or "").strip()
    lowered = text.lower()

    label = "neutral"
    confidence = 0.6

    nervous_keywords = ["紧张", "慌", "不会", "不太会", "不知道", "没想好"]
    confident_keywords = ["可以", "没问题", "擅长", "熟悉", "有经验", "我做过", "能"]

    if any(k in text for k in nervous_keywords):
        label = "nervous"
        confidence = 0.82
    elif any(k in text for k in confident_keywords) or "!" in text or "！" in text:
        label = "confident"
        confidence = 0.78
    elif "?" in text or "？" in text or "not sure" in lowered:
        label = "uncertain"
        confidence = 0.72

    return {
        "audio_session_id": req.audio_session_id,
        "emotion_label": label,
        "emotion_confidence": confidence,
    }
