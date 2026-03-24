# 客户端视角：后端实现机制说明

本文面向 **Android / 移动 App** 等客户端开发者，说明模拟面试后端「如何工作」，便于对接接口与理解数据流。HTTP 路径与字段细节见仓库内 [`backend/README.md`](../backend/README.md) 与 Swagger `http://<host>:8000/docs`。

## 总体架构

- **框架**：FastAPI，应用入口 [`backend/app/main.py`](../backend/app/main.py)。
- **路由前缀**：所有面试相关接口挂在 **`/api/interview`** 下（见 [`backend/app/api/router.py`](../backend/app/api/router.py)）。
- **大模型**：通过 **Agno** 调用 **DeepSeek**（兼容 OpenAI 协议），模型构造见 [`backend/app/services/llm_provider.py`](../backend/app/services/llm_provider.py)。未配置 `DEEPSEEK_API_KEY` 时，部分能力会降级（如固定文案、跳过 LLM 润色等），具体见各 Agent 实现。

## 双面试官与职责划分

后端用 **两个面试官 Agent** 串行覆盖整场面试（由编排器统一调度，不是并行抢话）：

| 角色 | 模块 | 典型输出 |
|------|------|----------|
| 技术面试官 | [`technical_agent.py`](../backend/app/services/technical_agent.py) | 开场白、技术 RAG 题润色、**项目深挖**（含 `FOLLOWUP:0/1` 机器行 + 题干） |
| 非技术面试官 | [`behavioral_agent.py`](../backend/app/services/behavioral_agent.py) | 行为 RAG 题润色、技术→非技术**过渡语**、情景故事题 |

另有：

- **单题异步评估**：[`answer_evaluator.py`](../backend/app/services/answer_evaluator.py)，在候选人提交每题答案后由后台任务写入 `qa_history[].async_evaluation`。
- **终局综合评估**：[`evaluator.py`](../backend/app/services/evaluator.py) + [`report_markdown.py`](../backend/app/services/report_markdown.py)，仅在面试 `phase == completed` 后通过评估接口拉取。

## 会话编排（状态机）

核心逻辑在 [`orchestrator.py`](../backend/app/services/orchestrator.py)：

1. **`InterviewSession`** 保存 `session_id`、`jd`、`resume`、当前 **`phase`**、`qa_history`、各阶段计数器（技术 RAG 已问数、项目轮次、行为 RAG、情景轮次等）。
2. **阶段顺序**（概念上）：自我介绍 → 技术 RAG → 技术项目深挖 → 行为 RAG（若有题库）→ 行为情景故事 → 结束。具体题量由文件顶部常量（如 `TECH_RAG_COUNT`、`TECH_PROJECT_ROUNDS` 等）控制，以代码为准。
3. **每题**通过 `add_qa` 写入历史，并对题干做规范化（如去换行、部分环节去句首寒暄），保证存库与返回给客户端的文本一致。
4. **项目深挖**返回二元组 `(题目, is_follow_up)`：模型首行输出 `FOLLOWUP:0|1`，服务端解析后写入 `meta.is_follow_up`；首轮项目题强制非追问。

## 题库与 RAG

当前技术/行为题库来自 **Mock 检索** [`mock_rag.py`](../backend/app/services/mock_rag.py)（按 JD + 简历文本做简单关键词匹配），可替换为真实向量检索而不改接口形态。

## 简历如何进入模型

- 简历在创建会话时进入 `InterviewSession.resume`，可为 **纯字符串** 或 **结构化 JSON**（与 `StructuredResume` 字段一致）。
- 送入 LLM 前经 [`resume_text.py`](../backend/app/services/resume_text.py) 格式化为可读摘要。
- **PDF 上传解析**：`POST /api/interview/parse-resume` 返回 `structured_resume`，客户端宜 **原样放入** 下一步 `POST /api/interview/session` 的 `resume` 字段。

## 持久化（服务端）

- **进程内缓存**：`_sessions` 字典，热路径读写在内存。
- **PostgreSQL（可选）**：若配置 `POSTGRES_DSN`，[`persistence.py`](../backend/app/services/persistence.py) 将会话快照与终局报告（按 `qa_fingerprint`）写入表 `interview_sessions`、`interview_reports`，便于重启恢复与多实例共享（仍需注意多 worker 时内存与 DB 一致性）。
- **终局报告内存缓存**：[`report_service.py`](../backend/app/services/report_service.py) 在进程内按 `session_id` 缓存；命中指纹时也可走 DB。

当前面试 HTTP API **无 JWT**；鉴权若需要应在网关或后续版本单独加。

## 客户端建议持有的状态

- **必存**：`session_id`、当前 `phase`、最后一题的 `question` / `question_number` / `is_follow_up`。
- **建议**：本地保留用户上传的 PDF 路径或副本，便于「我的简历」离线打开；结构化 JSON 可与 `session_id` 关联便于重试创建会话。
- **轮询**：提交答案后可间隔拉取 `GET /api/interview/session/{session_id}`，直到对应题的 `async_evaluation` 非空（或超时提示），再展示单题反馈。

更多接口顺序与示例请求见 [`backend/README.md`](../backend/README.md) 与 [`backend/docs/Swagger测试流程.md`](../backend/docs/Swagger测试流程.md)。
