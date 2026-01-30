# 模拟面试 AI Agent 后端（FastAPI）

针对应届毕业生互联网行业的模拟面试 Agent 原型，**B 角色：后端架构 + Agno 框架集成**。

> **快速开始**：查看 [QUICKSTART.md](./QUICKSTART.md) 获取 5 步快速运行指南  
> **详细安装**：查看 [INSTALL.md](./INSTALL.md) 获取完整安装说明和问题排查
## 快速开始

### 前置要求

- Python 3.10 或更高版本
- DeepSeek API Key（获取方式：访问 [DeepSeek 官网](https://www.deepseek.com/) 注册并获取）

### 安装步骤

1. **克隆项目**
   ```bash
   git clone <项目地址>
   cd interview-agent-proto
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
   
   在项目根目录创建 `.env` 文件：
   ```
   DEEPSEEK_API_KEY=your_api_key_here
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

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 服务与文档入口 |
| GET | `/health` | 健康检查（含 Agent 是否就绪） |
| POST | `/api/interview/parse-resume` | **新增**：上传简历文件（PDF）并解析为结构化 JSON |
| POST | `/api/interview/create-session` | **新增**：创建面试会话并获取第一个问题（交互式流程） |
| POST | `/api/interview/next-question` | **新增**：获取下一个问题（基于用户回答） |
| GET | `/api/interview/session/{session_id}` | **新增**：获取会话摘要和问答历史 |
| POST | `/api/interview/evaluate-answer` | **新增**：评估单个问题的回答（多维度评分+改进建议） |
| POST | `/api/interview/evaluate-comprehensive` | **新增**：生成综合评估报告（最终总分+总体评估+每题详情） |
| POST | `/api/interview/analyze-position-greet` | **B②**：根据 JD + 简历生成开场问题（单次，无会话） |
| POST | `/api/interview/analyze-answer-report` | **B⑤**：根据用户回答与情感结果生成分析报告 |
| POST | `/api/interview/emotion-stub` | **C 预留**：情感识别占位 |
| POST | `/api/interview/follow-up` | **D 预留**：追问/压力面占位 |

### 分析岗位并开场提问（B②）

请求体：

```json
{
  "jd": "后端开发工程师，负责系统架构设计，要求熟练掌握 Python 和分布式系统。",
  "resume": "候选人张三，有微服务项目经验，熟悉 Docker 和 Kubernetes。"
}
```

响应：

```json
{
  "question": "由 Agent 生成的开场提问"
}
```

### 分析用户回答及情感识别结果，给出分析报告（B⑤）

请求体（`user_answer` 必填，其余可选，便于结合 C 的情感结果与上下文）：

```json
{
  "user_answer": "我在项目中负责订单服务的重构，用消息队列做了削峰填谷。",
  "question_asked": "请介绍一个你负责过的有技术难点的项目。",
  "emotion_label": "confident",
  "emotion_confidence": 0.85,
  "jd": "后端开发工程师，熟悉分布式与消息中间件。",
  "resume": "张三，有微服务与 Kafka 经验。"
}
```

响应：

```json
{
  "report": "1. 回答要点概括：...\n2. 与岗位/问题的匹配度评价：...\n3. 亮点与不足：...\n4. 情感表现简评：...\n5. 改进建议：..."
}
```
 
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
│   │   ├── agent.py      # Agno Agent、开场提问(B②)、分析报告(B⑤)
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
   解析后的 JSON 可直接用于 `analyze-position-greet` 接口

### 详细文档

查看 [RESUME_PARSER_README.md](./RESUME_PARSER_README.md) 了解：
- 支持的文件格式（目前仅 PDF）
- API 接口说明
- 结构化 JSON 格式
- 安装和配置指南

## 交互式面试流程（新增）

项目现在支持**完整的交互式面试流程**，面试官 AI 会根据用户回答生成下一个问题。

### 快速开始

1. **创建会话并获取第一个问题**：
   ```bash
   curl -X POST "http://127.0.0.1:8000/api/interview/create-session" \
     -H "Content-Type: application/json" \
     -d '{
       "jd": "后端开发工程师，要求 Python 和分布式系统经验",
       "resume": "张三，有3年Python开发经验"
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
