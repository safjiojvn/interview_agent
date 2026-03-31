# 模拟面试 AI Agent

面向互联网岗位求职训练的模拟面试系统，核心由三部分组成：

- `backend/`：FastAPI 后端，负责面试编排、多智能体提问、单题评估与终局报告。
- `asr_service/`：独立语音识别服务，负责音频转写与语速统计（可选接入）。
- `front/`：Android 客户端（Jetpack Compose）。

---

## 项目亮点

- **双面试官编排**：技术面试官与非技术面试官串行协作，阶段切换清晰。
- **追问链路可控**：同一题内支持多轮追问分段，既自然又便于复盘。
- **评估闭环完整**：每题异步评估 + 终局综合评估（雷达维度、总评、建议）。
- **报告交付友好**：支持结构化结果与 Markdown/HTML/PDF 报告输出。
- **语音能力可扩展**：ASR 服务可独立部署，便于与移动端录音链路集成。

---

## 仓库结构

```text
interview_agent/
├── backend/               # 模拟面试主后端（FastAPI + Agno + DeepSeek）
│   ├── app/               # 业务代码（api、schemas、services、prompts）
│   ├── docs/              # 调试与对接文档
│   ├── run.py             # 本地启动脚本
│   └── README.md
├── front/                 # Android 客户端（Jetpack Compose）
└── asr_service/           # 独立 ASR 微服务（FastAPI + FunASR）
```

---

## 快速启动（后端）

```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

在 `backend/.env` 中配置：

- `DEEPSEEK_API_KEY`（建议配置）
- `DEEPSEEK_MODEL_ID`（可选，默认 `deepseek-chat`）
- `POSTGRES_DSN`（可选，用于会话与报告持久化）

启动：

```powershell
python run.py
```

---

## 其他模块

- Android 客户端：使用 Android Studio 打开 `front/` 即可。
- ASR 服务：见 `asr_service/README.md`。
- 后端详细说明：见 `backend/README.md` 与 `backend/app/README.md`。
