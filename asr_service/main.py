import asyncio
import io
import os
import struct
import tempfile
import time
import uuid
import wave
from dataclasses import dataclass, field
from typing import Dict, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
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

        # 优化：使用 paraformer-zh 模型，针对中文面试场景
        # 可选模型：
        #   - "paraformer-zh" : 通用中文模型（推荐，兼顾精度和速度）
        #   - "paraformer-zh-16k-common" : 16k采样率通用模型（最稳定）
        #   - "fsmn-vad" : 语音活动检测模型
        #   - "ct-punc" : 标点恢复模型
        device = "cpu"  # default to CPU for maximum compatibility on Windows

        # 优化：添加 VAD 和标点模型，提升识别准确率
        _asr_model = AutoModel(
            model="paraformer-zh",
            model_revision="v2.0.4",
            vad_model="fsmn-vad",
            vad_model_revision="v2.0.4",
            punc_model="ct-punc",
            punc_model_revision="v2.0.4",
            device=device,
            disable_update=True,
        )
        return _asr_model


SAMPLE_RATE = 16000
SAMPLE_WIDTH_BYTES = 2  # pcm_s16le
CHANNELS = 1

SESSION_TTL_SECONDS = 10
CLEANUP_INTERVAL_SECONDS = 2

# 面试场景热词（可以根据实际需求扩展）
INTERVIEW_HOTWORDS = [
    "面试", "简历", "项目", "经验", "技术", "开发", "工程师",
    "Python", "Java", "前端", "后端", "数据库", "架构", "性能",
    "优化", "团队", "协作", "问题", "解决", "设计", "模式",
    "微服务", "分布式", "缓存", "队列", "容器", "云原生",
    "薪资", "期望", "优势", "缺点", "职业规划", "离职原因",
]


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


def _normalize_audio(pcm_bytes: bytes) -> bytes:
    """
    音频规范化处理：
    1. 检测并修正 DC offset（直流偏置）
    2. 自动增益控制（AGC）使音量适中
    3. 去除静音过长的片段
    """
    if len(pcm_bytes) < 4:
        return pcm_bytes

    # 解析 PCM 数据
    num_samples = len(pcm_bytes) // 2
    samples = []
    for i in range(num_samples):
        sample = struct.unpack_from('<h', pcm_bytes, i * 2)[0]
        samples.append(sample)

    if not samples:
        return pcm_bytes

    # 计算均值（DC offset）
    mean = sum(samples) / len(samples)

    # 找出最大绝对值用于归一化
    max_abs = max(abs(s - mean) for s in samples)
    if max_abs < 100:  # 几乎静音的音频直接返回
        return pcm_bytes

    # 目标范围：[-16000, 16000]，接近 CD 音量的 75%
    target_max = 16000
    scale = target_max / max_abs if max_abs > 0 else 1.0
    scale = min(scale, 3.0)  # 防止过度放大

    # 应用归一化
    normalized = []
    for s in samples:
        normalized_sample = int((s - mean) * scale)
        # 限制在 int16 范围内
        normalized_sample = max(-32768, min(32767, normalized_sample))
        normalized.append(normalized_sample)

    # 重新打包为 PCM
    result = bytearray()
    for s in normalized:
        result.extend(struct.pack('<h', s))

    return bytes(result)


def _pcm_to_wav(pcm_bytes: bytes, sample_rate: int = SAMPLE_RATE) -> bytes:
    """
    将 PCM 字节转换为 WAV 格式
    FunASR 对 WAV 格式的识别效果更好
    """
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as wav_file:
        wav_file.setnchannels(CHANNELS)
        wav_file.setsampwidth(SAMPLE_WIDTH_BYTES)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(pcm_bytes)
    return buffer.getvalue()


async def _recognize_pcm(pcm_bytes: bytes) -> str:
    """
    核心识别函数：PCM → 文本
    使用 asyncio 超时保护，防止模型推理无限阻塞
    """
    if not pcm_bytes:
        return ""

    duration = len(pcm_bytes) / (SAMPLE_RATE * SAMPLE_WIDTH_BYTES)
    print(f"[ASR] 音频: {len(pcm_bytes)} bytes, {duration:.2f}s")

    # 保存音频以便调试（只保留最新一个）
    debug_path = os.path.join(tempfile.gettempdir(), "asr_debug.wav")
    try:
        with open(debug_path, "wb") as f:
            f.write(_pcm_to_wav(pcm_bytes))
        print(f"[ASR] 调试音频已保存: {debug_path} ({os.path.getsize(debug_path)} bytes)")
    except Exception as e:
        print(f"[ASR] 保存调试音频失败: {e}")

    # 音频质量诊断
    import struct as _struct
    samples = list(_struct.unpack(f"<{len(pcm_bytes)//2}h", pcm_bytes))
    if samples:
        max_amp = max(abs(s) for s in samples)
        avg_amp = sum(abs(s) for s in samples) / len(samples)
        non_zero = sum(1 for s in samples if abs(s) > 100)
        print(f"[ASR] 音频诊断 - 最大振幅: {max_amp}, 平均振幅: {avg_amp:.1f}, "
              f"非静音样本: {non_zero}/{len(samples)} ({100*non_zero/len(samples):.1f}%)")
        if max_amp < 500:
            print("[ASR] ⚠️ 音频振幅过低（<500），可能无法识别，请检查麦克风")
        if non_zero / len(samples) < 0.1:
            print("[ASR] ⚠️ 非静音样本比例过低（<10%），音频可能基本为静音")

    # 音频预处理
    normalized_pcm = _normalize_audio(pcm_bytes)
    wav_bytes = _pcm_to_wav(normalized_pcm)
    print(f"[ASR] WAV: {len(wav_bytes)} bytes")

    model = await get_asr_model()
    print(f"[ASR] 模型就绪")

    hotword_str = " ".join(INTERVIEW_HOTWORDS)

    # 使用 asyncio 超时保护：最长等待 60 秒
    GENERATE_TIMEOUT = 60.0

    async def _generate_with_timeout(*args, **kwargs):
        loop = asyncio.get_event_loop()
        return await asyncio.wait_for(
            loop.run_in_executor(None, lambda: model.generate(*args, **kwargs)),
            timeout=GENERATE_TIMEOUT,
        )

    res = None
    last_error = None

    # 方案1：临时文件 + 关闭 VAD（短音频不启用VAD，避免过滤掉有效语音）
    try:
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False, mode='wb') as tmp:
            tmp.write(wav_bytes)
            tmp_path = tmp.name
        print(f"[ASR] 方案1(文件+VAD关闭): {tmp_path}")
        res = await _generate_with_timeout(
            input=tmp_path,
            batch_size_s=300,
            hotword=hotword_str,
            disable_punc=False,
            vad_model="fsmn-vad",
            vad_args={"max_single_segment_time": 60000},  # 允许长段不过滤
        )
        print(f"[ASR] 方案1成功: {res}")
    except asyncio.TimeoutError:
        last_error = "方案1超时(60s)"
        print(f"[ASR] {last_error}")
    except Exception as e:
        last_error = f"方案1失败: {e}"
        print(f"[ASR] {last_error}")

    # 方案2：临时文件 + 完全不传 VAD 参数
    if res is None:
        try:
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False, mode='wb') as tmp:
                tmp.write(wav_bytes)
                tmp_path = tmp.name
            print(f"[ASR] 方案2(文件+无VAD参数)...")
            res = await _generate_with_timeout(
                input=tmp_path,
                batch_size_s=300,
                hotword=hotword_str,
            )
            print(f"[ASR] 方案2成功: {res}")
        except asyncio.TimeoutError:
            last_error = "方案2超时"
            print(f"[ASR] {last_error}")
        except Exception as e:
            last_error = f"方案2失败: {e}"
            print(f"[ASR] {last_error}")

    # 方案3：直接传 bytes + vad_kwargs 关闭检测
    if res is None:
        try:
            print("[ASR] 方案3(字节+vad_kwargs)...")
            res = await _generate_with_timeout(
                input=wav_bytes,
                data_type="wav",
                sample_rate=SAMPLE_RATE,
                hotword=hotword_str,
                vad_kwargs={"max_single_segment_time": 60000},
            )
            print(f"[ASR] 方案3成功: {res}")
        except asyncio.TimeoutError:
            last_error = "方案3超时"
            print(f"[ASR] {last_error}")
        except Exception as e:
            last_error = f"方案3失败: {e}"
            print(f"[ASR] {last_error}")

    if res is None:
        print(f"[ASR] 所有方案失败: {last_error}")
        return ""

    print(f"[ASR] 原始返回 type={type(res)}, value={res}")

    def _normalize_text(t: str) -> str:
        t = (t or "").strip()
        t = t.replace(" ", "").replace("　", "")
        return t

    try:
        if isinstance(res, list) and res:
            item = res[0]
            print(f"[ASR] 列表项: {item}")
            if isinstance(item, dict):
                text = item.get("text", "")
                sentence_info = item.get("sentence_info", [])
                if sentence_info and not text:
                    text = "".join(s.get("text", "") for s in sentence_info)
                return _normalize_text(text)
            return _normalize_text(str(item))
        if isinstance(res, dict):
            text = res.get("text", "")
            return _normalize_text(text)
    except Exception as e:
        print(f"[ASR] 解析异常: {e}")

    result = _normalize_text(str(res))
    print(f"[ASR] 最终结果: '{result}'")
    return result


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
    """
    分片 ASR 接口

    参数：
    - session_id: 会话 ID（可选，自动生成）
    - seq: 分片序号（从 0 开始）
    - is_last: 是否是最后一片
    - file: 音频分片数据

    返回：
    - audio_session_id: 会话 ID
    - seq: 当前分片序号
    - is_last: 是否最后一片
    - partial_text: 非最后一片时的实时转写结果
    - final_text: 最后一片时的完整转写结果
    - speech_rate: 语速（字数/秒）
    - duration_seconds: 音频总时长（秒）
    """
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

    # 计算当前音频时长
    duration_sec = len(pcm) / (SAMPLE_RATE * SAMPLE_WIDTH_BYTES)

    # 计算语速
    speech_rate = 0
    if duration_sec > 0 and partial_text:
        speech_rate = len(partial_text) / duration_sec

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
        "speech_rate": round(speech_rate, 2) if partial_text else 0,
        "duration_seconds": round(duration_sec, 2),
    }


@app.post("/asr/transcribe")
async def asr_transcribe(
    file: UploadFile = File(...),
    use_enhanced: str = Form("true"),
):
    """
    完整音频转写 API

    参数：
    - file: 音频文件（支持 PCM、WAV、MP3 等格式）
    - use_enhanced: 是否使用增强模式（VAD + 标点），默认 true
    """
    data = await file.read()

    # 如果是 PCM 格式，进行规范化处理
    if file.content_type == "application/octet-stream" or file.filename.endswith(".pcm"):
        data = _normalize_audio(data)

    text = await _recognize_pcm(data)

    # 检测语速（字数/秒）用于评估回答质量
    speech_rate = 0
    duration_sec = len(data) / (SAMPLE_RATE * SAMPLE_WIDTH_BYTES)
    if duration_sec > 0 and text:
        speech_rate = len(text) / duration_sec

    return {
        "text": text,
        "speech_rate": round(speech_rate, 2),
        "duration_seconds": round(duration_sec, 2),
    }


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
