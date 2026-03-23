# 模拟面试 AI Agent 后端（FastAPI）

针对应届毕业生互联网行业的模拟面试 Agent 原型，**B 角色：后端架构 + Agno 框架集成**。

> **快速开始**：查看 [QUICKSTART.md](./QUICKSTART.md) 获取 5 步快速运行指南  
> **详细安装**：查看 [INSTALL.md](./INSTALL.md) 获取完整安装说明和问题排查  
> **Swagger 联调**：在 `http://127.0.0.1:8000/docs` 按步骤测试全流程，见 [docs/Swagger测试流程.md](./docs/Swagger测试流程.md)

## 如何运行后端（从零到可用）

下面以 **Windows / PowerShell** 为主说明（Linux/Mac 也基本一致）。

### 0. 前置条件

- Python **3.10+**
- MySQL **8.x**（或兼容版本）
- DeepSeek API Key（用于 LLM 能力；没有 Key 也可以先跑通 `/health`、鉴权与部分不依赖 LLM 的接口）

### 1. 进入后端目录

本仓库后端位于 `backend/`，后续命令默认在该目录执行：

```bash
cd backend
```

### 2. 创建并激活虚拟环境（推荐）

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量（`.env`）

项目会在启动时加载 `.env`（见 `app/main.py` 与 `app/core/config.py`）。请在 **`backend/` 目录** 创建 `.env`，最常用的是：

```env
# LLM（可选，但建议配置）
DEEPSEEK_API_KEY=your_api_key_here

# 数据库（强烈建议显式配置，避免使用默认 root/root）
DATABASE_URL=mysql+asyncmy://<user>:<pass>@127.0.0.1:3306/interview_agent?charset=utf8mb4
#因为我们使用SQLPub中共享的数据库，DATABASE_URL的配置按照下面写（不要修改）：
DATABASE_URL=mysql+asyncmy://zjl_sql:SFm2QNwQPbMo9P0v@mysql6.sqlpub.com:3311/interview_agent_sql
# JWT（建议在非本地环境务必修改）
JWT_SECRET_KEY=please-change-me
```

说明：
- **`DATABASE_URL`**：使用 SQLAlchemy Async + asyncmy，格式为 `mysql+asyncmy://...`
- **`JWT_SECRET_KEY`**：用于签发/校验登录 token；本地可先随意，但部署务必改成强随机值

### 5. 准备数据库（MySQL）

后端启动时会自动创建表（见 `app/db/session.py:init_db()` 中的 `Base.metadata.create_all`），但你需要先创建数据库本身：

```sql
CREATE DATABASE IF NOT EXISTS interview_agent
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;
```

然后确认 `.env` 的 `DATABASE_URL` 指向该库，且账号有建表权限。

### 6. 启动服务

方式一（推荐，项目自带启动脚本）：

```bash
python run.py
```

方式二（直接用 uvicorn）：

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

启动后访问：
- 服务地址：`http://127.0.0.1:8000`
- Swagger 文档：`http://127.0.0.1:8000/docs`
- 健康检查：`GET /health`

### 7. 在 `/docs` 里测试注册/登录（JWT）

后端鉴权接口统一在 `/api/auth/*`：

- **注册**：`POST /api/auth/register`
- **登录（JSON 兼容接口）**：`POST /api/auth/login`
- **Swagger 授权（OAuth2 标准换 token）**：`POST /api/auth/token`
- **查看当前用户**：`GET /api/auth/me`

推荐在 Swagger 按以下顺序测试：

1) **注册**（`POST /api/auth/register`）

请求体示例：

```json
{
  "phone": "13800138000",
  "username": "test",
  "password": "abc12345"
}
```

2) 点右上角 **Authorize**（走 `POST /api/auth/token`）
- **Username**：填写手机号（例如 `13800138000`）
- **Password**：填写密码（例如 `abc12345`）

3) 调用 `GET /api/auth/me`
- 如果授权成功，会返回 `{id, phone, username}`
- 如果 token 失效/过期/未携带，会返回 401

> 备注：`POST /api/auth/login` 仍然可以在 `/docs` 里直接执行（JSON `phone/password`），适合前端按 JSON 登录的场景；但 Swagger 的 Authorize 按钮使用的是 OAuth2 标准流程，因此后端额外提供了 `POST /api/auth/token` 来匹配 Swagger 行为。

## 快速开始

### 前置要求

- Python 3.10 或更高版本
- DeepSeek API Key（获取方式：访问 [DeepSeek 官网](https://www.deepseek.com/) 注册并获取）

### 安装步骤

1. **克隆项目**
   ```bash
   git clone <项目地址>
   cd <项目目录>
   cd backend
   ```

2. **创建虚拟环境（推荐）**
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate
   
   # Linux/Mac
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

4. **配置环境变量**
   
   在 `backend/` 目录创建 `.env` 文件，至少配置 DeepSeek Key；建议同时配置数据库与 JWT（完整示例见上文「如何运行后端（从零到可用）」）：

   ```env
   DEEPSEEK_API_KEY=your_api_key_here
   DATABASE_URL=mysql+asyncmy://<user>:<pass>@127.0.0.1:3306/interview_agent?charset=utf8mb4
   JWT_SECRET_KEY=please-change-me
   ```

   将 `your_api_key_here` 替换为你的实际 API Key。

5. **启动服务**
   ```bash
   python run.py
   ```

6. **访问 API 文档**
   
   浏览器打开：http://127.0.0.1:8000/docs

### 详细安装指南

查看 [INSTALL.md](./INSTALL.md) 获取完整的安装说明和常见问题解决方案。

## 启动方式

**方式一（推荐）**

```bash
python run.py
```

**方式二**

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

服务默认在 `http://127.0.0.1:8000`（也可用 `http://localhost:8000`）。  
**交互式文档**：`http://127.0.0.1:8000/docs` —— 需先执行 `python run.py` 启动服务后再访问；未启动时可在浏览器打开 `docs/offline-api.html` 查看离线 API 说明。

## 常见问题（快速排查）

- **数据库连不上 / 报 `Access denied`**
  - 检查 `.env` 的 `DATABASE_URL` 用户名/密码/主机/端口/库名是否正确
  - 确认 MySQL 服务已启动、端口可访问、账号对 `interview_agent` 有权限（至少建表/读写）

- **启动时报 `Unknown database 'interview_agent'`**
  - 先在 MySQL 中创建数据库（见上文「准备数据库（MySQL）」）

- **接口返回 401（未授权）**
  - 先在 `/docs` 点右上角 **Authorize**，用手机号/密码获取 token
  - 或直接调用 `POST /api/auth/login` 获取 `access_token`，并在请求头带上 `Authorization: Bearer <token>`

- **`/docs` 能打开但某些接口 500**
  - 先调用 `GET /health` 确认服务启动无异常
  - LLM 相关接口若报错，检查 `DEEPSEEK_API_KEY` 是否已配置

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 服务与文档入口 |
| GET | `/health` | 健康检查（含 Agent 是否就绪） |
| POST | `/api/interview/parse-resume` | **新增**：上传简历文件（PDF）并解析为结构化 JSON |
| POST | `/api/interview/create-session` | **新增**：创建面试会话并获取第一个问题（交互式流程） |
| POST | `/api/interview/next-question` | **新增**：获取下一个问题（基于用户回答） |
| GET | `/api/interview/session/{session_id}` | **新增**：获取会话摘要和问答历史 |
| GET | `/api/interview/session/{session_id}/evaluation` | **新增**：查看面试评估结果（综合得分、双雷达图、能力分析、面试复盘、总点评与提升建议） |
| POST | `/api/interview/parse-resume` | **B⑤**：上传简历并解析为结构化 JSON |

开场表述（如「你好，欢迎参加本次面试，请先做个自我介绍」）已并入「创建面试会话」：调用 `POST /api/interview/create-session` 时会同时生成开场表述并返回 `first_question`。单场面试**最多** 20 题；面试官 AI 可在认为技术、非技术、项目等考察得差不多时提前结束，也可在达到 20 题时结束。结束时 `POST /api/interview/next-question` 的响应中 `interview_ended` 为 `true`，并返回 `end_message`，前端可据此结束面试流程。

### 查看面试评估结果

面试结束后，前端可请求 `GET /api/interview/session/{session_id}/evaluation` 获取完整评估（无需单题评估等接口，均由该接口内部完成）。响应包含：

- **overall_score**：综合得分（0-100）
- **technical_radar**：技术层面雷达图五维度（0-100）：语言核心功底、数据结构与算法、系统设计与架构、网络编程与并发、工程实践与工具链
- **non_technical_radar**：非技术层面雷达图五维度（0-100）：自我认知、学习能力、项目复盘能力、团队协作能力、抗压能力
- **ability_analysis**：技术/非技术各维度的能力分析文字
- **interview_replay**：面试复盘，每道题含：问题描述、出题思路、用户回答摘要、本题得分、优化建议
- **final_summary**：总点评（total_comment）、个人提升建议（improvement_suggestions）

前端可据此绘制双雷达图、展示能力分析、复盘列表与总建议。

## 项目结构

```
interview-agent-proto/
├── app/
│   ├── main.py          # FastAPI 应用入口
│   ├── api/
│   │   ├── __init__.py   # 聚合 api_router
│   │   └── routes.py     # 面试相关路由（B/C/D）
│   ├── core/
│   │   ├── __init__.py
│   │   ├── agent.py      # Agno Agent、开场表述（create-session 调用）、分析报告(B⑤)
│   │   └── resume_parser.py  # 简历解析（PDF/图片 → 结构化JSON）
│   └── schemas/
│       ├── __init__.py
│       └── interview.py  # 请求/响应 Pydantic 模型
├── main.py               # 本地快速验证（不启动服务）
├── run.py                # 启动 FastAPI 服务
└── requirements.txt
```

本地仅做 Agent 验证、不启动 HTTP 服务时，可运行：

```bash
python main.py
```

## 简历解析功能（新增）

项目现在支持上传 **PDF 格式的简历**，自动提取文本并转换为**结构化 JSON**。

**注意**：目前仅支持 PDF 格式，图片格式暂不支持。

### 快速开始

1. **上传简历文件**：
   ```bash
   curl -X POST "http://127.0.0.1:8000/api/interview/parse-resume" \
     -F "file=@resume.pdf"
   ```

2. **使用结构化简历**：
   解析后的 JSON 可直接用于 `create-session` 接口

### 详细文档

查看 [RESUME_PARSER_README.md](./RESUME_PARSER_README.md) 了解：
- 支持的文件格式（目前仅 PDF）
- API 接口说明
- 结构化 JSON 格式
- 安装和配置指南

## 交互式面试流程（新增）

项目现在支持**完整的交互式面试流程**：面试以「你好，欢迎参加本次面试，请先做个自我介绍」类开场；面试官 AI 会根据用户回答生成下一题（可追问上一问，也可围绕岗位与简历问其他题），并兼顾技术与非技术考察。单场**最多** 20 题；面试官认为技术、非技术、项目等问得差不多了可提前结束，或问满 20 题后结束；结束时 `next-question` 返回 `interview_ended: true` 及结束语。

### 快速开始

1. **创建会话并获取第一个问题**：
   ```bash
   curl -X POST "http://127.0.0.1:8000/api/interview/create-session" \
     -H "Content-Type: application/json" \
     -d '{
       "jd": "后端开发工程师，要求 Python 和分布式系统经验",
       "resume": "张三，后端约3年；订单中心 Python+MySQL+Redis；支付回调与对账；Go 微服务与 Docker 部署"
     }'
   ```

2. **用户回答后获取下一个问题**：
   ```bash
   curl -X POST "http://127.0.0.1:8000/api/interview/next-question" \
     -H "Content-Type: application/json" \
     -d '{
       "session_id": "your_session_id",
       "user_answer": "用户对上一个问题的回答"
     }'
   ```

### 详细文档

查看 [INTERACTIVE_INTERVIEW.md](./INTERACTIVE_INTERVIEW.md) 了解：
- 完整的 API 使用说明
- 前端集成示例
- 会话管理机制
- 与原有接口的区别
