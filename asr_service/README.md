# ASR 服务

## 这是什么

一个独立的 FastAPI 微服务，用于：

- **分片 ASR（伪实时）**：`POST /asr/chunk`
- **情绪分析占位（假的，用于 Demo）**：`POST /emotion/analyze`

## 环境要求

- **Python 3.10**（推荐，且 Windows 上建议必用 3.10：3.12/3.13 下依赖 `editdistance` 等 C 扩展易编译失败）
- FunASR
- PyTorch + torchaudio

说明：

- Windows 上 GPU 兼容性可能存在差异，本服务默认使用 **CPU 推理**，以保证 Demo 稳定。
- 若在 (base) 或 Python 3.12/3.13 下 `pip install -r requirements.txt` 报错（如 `editdistance` 编译失败），请用下方 Conda 新建 **Python 3.10** 环境再安装。

## 安装（推荐 Conda，必须 Python 3.10）

**先新建并激活 Python 3.10 环境（不要用 base 的 3.13）：**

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

示例（PowerShell）：

```powershell
curl.exe -X POST "http://127.0.0.1:8001/asr/chunk" -F "session_id=test-audio-1" -F "seq=0" -F "is_last=true" -F "file=@test.pcm"
```

### 2) 情绪分析（占位，假的）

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

## 与 B 的对接方式

前端拿到 `final_text` 后调用 B：

- `POST /api/interview/next-question`
- `user_answer = final_text`
- 可选：把 `emotion_label` / `emotion_confidence` 一起传给 B
