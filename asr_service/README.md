# ASR 服务

## 这是什么

一个独立的 FastAPI 微服务，用于：

- **分片 ASR（伪实时）**：`POST /asr/chunk`
- **完整音频转写**：`POST /asr/transcribe`
- **情绪分析占位（假的，用于 Demo）**：`POST /emotion/analyze`

## 核心优化

1. **音频预处理**：自动 DC offset 校正、自动增益控制（AGC）
2. **WAV 格式转换**：FunASR 对 WAV 格式识别效果更好
3. **VAD + 标点模型**：启用语音活动检测和标点恢复，提升准确率
4. **临时文件策略**：使用临时 WAV 文件确保跨平台稳定性

## 环境要求

- Python >= 3.8（建议 Python 3.10）
- FunASR
- PyTorch + torchaudio

说明：

- Windows 上 GPU 兼容性可能存在差异，本服务默认使用 **CPU 推理**，以保证 Demo 稳定。

## 安装（推荐 Conda）

创建并激活环境：

```bat
conda create -n asr python=3.10 -y
conda activate asr
python -m pip install -U pip
```

安装 PyTorch + torchaudio：

- CPU（推荐用于 Demo 稳定）：

```bat
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
```

安装服务依赖：

```bat
pip install -r requirements.txt
```

## 启动

### Windows

双击：

- `start_asr.bat`

或在终端运行：

```bat
python -m uvicorn main:app --host 0.0.0.0 --port 8001
```

健康检查：

- `GET http://127.0.0.1:8001/health`

## API

### 1) 分片 ASR

`POST /asr/chunk`（`multipart/form-data`）

字段：

- `session_id`：string（audio_session_id；Android 生成 UUID）
- `seq`：int（从 0 开始递增）
- `is_last`：bool（最后一片为 `true`）
- `file`：raw PCM 字节

音频标准：

- 编码：`pcm_s16le`
- 采样率：`16000`
- 声道：`mono`
- 分片时长：`500ms ~ 1s`

返回：

- 非最后一片：返回 `partial_text`
- 最后一片：返回 `final_text`，并清理该 session
- `speech_rate`：语速（字数/秒）
- `duration_seconds`：音频时长（秒）

示例（PowerShell）：

```powershell
curl.exe -X POST "http://127.0.0.1:8001/asr/chunk" -F "session_id=test-audio-1" -F "seq=0" -F "is_last=true" -F "file=@test.pcm"
```

### 2) 完整音频转写

`POST /asr/transcribe`（`multipart/form-data`）

字段：

- `file`：音频文件（支持 PCM、WAV、MP3）
- `use_enhanced`：是否使用增强模式（默认 true）

返回：

- `text`：转写文本
- `speech_rate`：语速（字数/秒）
- `duration_seconds`：音频时长（秒）

示例（PowerShell）：

```powershell
curl.exe -X POST "http://127.0.0.1:8001/asr/transcribe" -F "file=@test.wav"
```

### 3) 情绪分析（占位，假的）

`POST /emotion/analyze`（`application/json`）

请求体：

```json
{"text":"我有点紧张，这个问题我不太会","audio_session_id":"test-audio-1"}
```

示例（PowerShell，使用文件避免转义问题）：

```powershell
'{"text":"我有点紧张，这个问题我不太会"}' | Out-File -Encoding ascii req.json
curl.exe -X POST "http://127.0.0.1:8001/emotion/analyze" -H "Content-Type: application/json" --data-binary "@req.json"
```

响应示例：

```json
{"audio_session_id":"test-audio-1","emotion_label":"nervous","emotion_confidence":0.82}
```

## 常见问题排查

### 1. 识别结果与说话内容完全不相关

可能原因：

1. **音频格式问题**：确保前端发送的是正确的 PCM 格式（pcm_s16le、16kHz、mono）
2. **采样率不匹配**：检查前端录音时设置的采样率是否为 16000
3. **音频编码错误**：检查浏览器录音 API 返回的数据格式

前端调试建议：

```javascript
// 在开始录音前检查音频格式
audioContext = new AudioContext({ sampleRate: 16000 });
const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
const source = audioContext.createMediaStreamSource(stream);
const processor = audioContext.createScriptProcessor(4096, 1, 1);
console.log('录音上下文采样率:', audioContext.sampleRate); // 应该是 16000
```

### 2. 识别结果有乱码或符号

原因：FunASR 在中文识别时可能返回带空格的文本，规范化处理会移除多余空格。

### 3. 识别延迟过高

建议：

- 使用分片传输（`/asr/chunk`）而非一次性传输
- 减少分片大小（建议 500ms-1s）
- 如需更快响应，可考虑使用流式 API

### 4. 某些专业词汇识别不准

可以添加自定义热词：

```python
# 在 get_asr_model() 中添加
_asr_model = AutoModel(
    model="paraformer-zh",
    vad_model="fsmn-vad",
    punc_model="ct-punc",
    hotword="Python 微服务 分布式 缓存",
    device=device,
)
```

## 与 B 的对接方式

前端拿到 `final_text` 后调用 B：

- `POST /api/interview/next-question`
- `user_answer = final_text`
- 可选：把 `emotion_label` / `emotion_confidence` 一起传给 B
