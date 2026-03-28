# 模拟面试 AI Agent

面向应届毕业生互联网岗位的端到端模拟面试系统：**FastAPI 后端**（双面试官 Agent + 评估报告）+ **Android 客户端**（`front/`）+ 可选 **ASR 服务**（`asr_service/`）。

---

## 仓库结构

```text
interview_agent/
├── APP/                   # 客户端视角：后端机制说明（对接必读）
│   └── README.md
├── backend/               # 模拟面试 HTTP API（FastAPI + Agno + DeepSeek）
│   ├── app/               # 应用代码（main、api、schemas、services）
│   ├── docs/              # Swagger 流程、评估与前端展示说明等
│   ├── run.py             # 本地启动 uvicorn（默认 8000）
│   ├── requirements.txt
│   ├── .env               # 本地密钥与数据库（勿提交真实密钥到公开仓库）
│   └── README.md          # 接口列表与前端对接说明
├── front/                 # Android（Jetpack Compose）
└── asr_service/           # 独立语音识别服务（FastAPI）
```

更细的后端目录说明见 [`backend/app/README.md`](backend/app/README.md)。

---

## 启动后端

### 1. 环境与依赖

在 **PowerShell** 或终端中：

```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

建议使用 **Python 3.10+**。

### 2. 配置 `backend/.env`

在 **`backend` 目录** 下创建或编辑 `.env`（[`app/config.py`](backend/app/config.py) 会加载该文件）。

| 变量 | 是否必填 | 说明 |
|------|----------|------|
| `DEEPSEEK_API_KEY` | **强烈建议** | DeepSeek API Key；不配置时部分 LLM 能力降级或报错（如项目深挖、情景题）。 |
| `DEEPSEEK_MODEL_ID` | 可选 | 默认 `deepseek-chat`。 |
| `POSTGRES_DSN` | 可选 | PostgreSQL 连接串，例如 `postgresql://postgres:密码@127.0.0.1:5432/interview_agent`。配置后会话与终局报告会持久化到库；不配置则主要依赖进程内内存。 |

示例（请按本机修改密码与库名）：

```env
DEEPSEEK_API_KEY=你的_key
DEEPSEEK_MODEL_ID=deepseek-chat
POSTGRES_DSN=postgresql://postgres:你的密码@127.0.0.1:5432/interview_agent
```

不要将含真实密钥的 `.env` 提交到公共仓库。

### 3. 启动命令

```powershell
cd backend
.\venv\Scripts\activate
python run.py
```

等价于带热重载的 uvicorn（见 `run.py`）。启动后：

- 文档：<http://127.0.0.1:8080/docs>
- 健康检查：<http://127.0.0.1:8080/health>

### 4. 相关文档

- **接口路径与前端对接顺序**：[backend/README.md](backend/README.md)
- **后端在做什么（状态机、Agent、持久化）**：[APP/README.md](APP/README.md)
- **Swagger 逐步联调**：[backend/docs/Swagger测试流程.md](backend/docs/Swagger测试流程.md)
- **评估 JSON 与报告展示**：[backend/docs/评估接口与前端报告展示.md](backend/docs/评估接口与前端报告展示.md)

---

## 启动 Android 客户端

使用 Android Studio 打开 **`front/`**，同步 Gradle 后选择模拟器或真机运行。  
访问本机后端时注意：模拟器常用 **`http://10.0.2.2:8000`** 代替 `127.0.0.1`。

---

## 启动 ASR 服务（可选）

```powershell
cd asr_service
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8001
```

详见 [asr_service/README.md](asr_service/README.md)。

---

## 扩展方向（简述）

- 将 `mock_rag` 替换为真实向量检索；按需增加登录鉴权与对象存储（简历 PDF）。
- 在保持编排与接口稳定的前提下优化 Prompt、题量配置与评估维度。
