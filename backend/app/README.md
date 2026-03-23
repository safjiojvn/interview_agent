# `app/` 目录说明

扁平结构：**配置在根、`schemas` 按主题分文件、`services` 平铺模块、`api` 仅路由层**；不再使用 `api/v1/endpoints`、`schemas/interview`、`services/llm` 等深层嵌套。

## 顶层

| 文件 | 职责 |
|------|------|
| `main.py` | FastAPI 应用、生命周期、健康检查 |
| `config.py` | 环境变量与 `settings`（DeepSeek 等） |

## `api/`

| 文件 | 职责 |
|------|------|
| `router.py` | 挂载 `/api`，包含 `interview` 子路由 |
| `routes_interview.py` | 面试会话、答题、摘要、终局评估、简历解析等 HTTP 端点 |

## `schemas/`

| 文件 | 职责 |
|------|------|
| `resume.py` | 结构化简历与联系方式等模型 |
| `session.py` | 创建会话、下一题、会话摘要请求/响应 |
| `evaluation.py` | 终局评估、雷达图、逐题复盘等响应模型 |
| `upload.py` | 简历上传解析响应 |
| `__init__.py` | 对外统一导出（兼容 `from app.schemas import ...`） |

## `services/`

| 文件 | 职责 |
|------|------|
| `llm_provider.py` | Agno + DeepSeek 模型构造 |
| `resume_text.py` | 简历转 LLM 可读文本 |
| `resume_parser.py` | PDF 提取 + LLM 结构化简历 |
| `mock_rag.py` | 技术/行为题 mock 检索（可替换为真 RAG） |
| `technical_agent.py` | 技术面试官 Agent（RAG 润色、项目深挖） |
| `behavioral_agent.py` | 非技术面试官 Agent（软实力、情景追问） |
| `answer_evaluator.py` | 单题异步评估 |
| `evaluator.py` | 终局 LLM 综合评估（JSON 结构化） |
| `report_markdown.py` | 终局报告 Markdown 渲染 |
| `report_radar_charts.py` | （可选）Matplotlib 生成雷达图 PNG/Base64；正式报告 Markdown 中雷达由客户端占位符插入 |
| `report_service.py` | 终局评估编排、内存缓存；`report_markdown` 经 API 返回给客户端 |
| `orchestrator.py` | 会话状态机、阶段切换、内存会话存储 |

## 请求路径（不变）

- 前缀：`/api/interview/...`（见 `router.py`）
