# 模拟面试后端（FastAPI）

应届毕业生互联网岗位 **模拟面试** 服务：技术 + 非技术双通道串行提问、单题异步评估、终局结构化评估与 Markdown 报告。

- **交互式联调**：[Swagger UI](http://127.0.0.1:8000/docs)（需先启动服务）
- **分步说明**：[docs/Swagger测试流程.md](./docs/Swagger测试流程.md)
- **评估与前端展示字段**：[docs/评估接口与前端报告展示.md](./docs/评估接口与前端报告展示.md)
- **代码结构说明**：[app/README.md](./app/README.md)
- **客户端理解后端机制**：[../APP/README.md](../APP/README.md)

---

## 基础 URL

| 项 | 值 |
|----|-----|
| 服务根路径 | `http://127.0.0.1:8000`（默认） |
| 面试 API 前缀 | **`/api/interview`** |
| OpenAPI | `GET /openapi.json`，文档 `GET /docs` |

---

## HTTP 接口一览

所有路径均相对于服务根（例如完整 URL：`http://127.0.0.1:8000/api/interview/session`）。

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/` | 服务信息入口 |
| GET | `/health` | 健康检查（含 Agent 是否就绪） |
| POST | `/api/interview/parse-resume` | `multipart/form-data`，字段名 **`file`**，上传 **PDF** 简历，返回结构化简历 + `raw_text` |
| POST | `/api/interview/session` | JSON 创建会话，返回 `session_id`、`first_question`、`phase` |
| POST | `/api/interview/answer` | JSON 提交上一题回答，返回下一题或结束态 |
| GET | `/api/interview/session/{session_id}` | 会话摘要（含完整 `qa_history`、异步评估等） |
| GET | `/api/interview/session/{session_id}/evaluation` | 终局评估（JSON，仅 `phase == completed` 后可调） |
| GET | `/api/interview/session/{session_id}/report.md` | 同上，返回 Markdown 纯文本下载 |

> 请求/响应体字段以 **Swagger `/docs`** 与 Pydantic 模型为准（[`app/schemas/session.py`](./app/schemas/session.py)、[`app/schemas/evaluation.py`](./app/schemas/evaluation.py) 等）。

### `POST /api/interview/session` 请求体要点

- `jd`（必填）：岗位描述。
- `resume`（必填）：**字符串** 或 **结构化对象**（与 `StructuredResume` 一致，通常来自 `parse-resume` 的 `structured_resume`）。
- `resume_url`（可选）：展示在报告中。
- `pressure_mode`（可选）：`gentle` | `normal` | `stress`。

### `POST /api/interview/answer` 响应要点

- `question`：下一题全文，或结束时的提示文案。
- `question_number`：当前已累计题目数。
- `is_follow_up`：项目深挖以服务端 `meta.is_follow_up` 为准；情景故事第 2 轮及以后同线深挖为 `true`；其余多为 `false`。
- `interview_ended` / `end_message` / `phase`：结束与当前环节。

---

## 前端 / App 如何对接（推荐顺序）

1. **（可选）上传 PDF**  
   `POST /api/interview/parse-resume`，`Content-Type: multipart/form-data`，表单字段 **`file`** = 简历 PDF。  
   读取响应中的 `structured_resume`。

2. **创建会话**  
   `POST /api/interview/session`，`Content-Type: application/json`，body 示例：
   ```json
   {
     "jd": "岗位描述文本……",
     "resume": { }
   }
   ```
   其中 `resume` 可直接填上一步返回的 **`structured_resume` 对象**（最稳）。  
   保存返回的 **`session_id`**，展示 **`first_question`**。

3. **答题循环**  
   用户输入答案后：`POST /api/interview/answer`，body：
   ```json
   {
     "session_id": "<uuid>",
     "user_answer": "用户文本回答"
   }
   ```
   - 若 `interview_ended == false`：展示 `question` 作为下一题。  
   - 若 `interview_ended == true`：展示 `end_message`，流程结束。

4. **（可选）单题评估**  
   提交答案后，服务端会异步写入 `qa_history[].async_evaluation`。  
   客户端可轮询 `GET /api/interview/session/{session_id}`，根据最后一题或指定条目是否已有 `async_evaluation` 决定 UI。

5. **终局报告**  
   仅在面试结束后：  
   - `GET /api/interview/session/{session_id}/evaluation` → JSON  
   - 或 `GET /api/interview/session/{session_id}/report.md` → Markdown 文件

### Base URL 配置说明

- 模拟器访问本机后端：Android 常用 `http://10.0.2.2:8000`（非 `127.0.0.1`）。
- 真机需保证手机与 PC 同网，并使用 PC 的局域网 IP。

### curl 示例

```bash
# 解析简历（PDF）
curl -s -X POST "http://127.0.0.1:8000/api/interview/parse-resume" -F "file=@resume.pdf"

# 创建会话
curl -s -X POST "http://127.0.0.1:8000/api/interview/session" \
  -H "Content-Type: application/json" \
  -d "{\"jd\": \"后端开发\", \"resume\": \"候选人简历纯文本或 JSON 字符串\"}"

# 提交答案
curl -s -X POST "http://127.0.0.1:8000/api/interview/answer" \
  -H "Content-Type: application/json" \
  -d "{\"session_id\": \"<uuid>\", \"user_answer\": \"……\"}"
```

---

## 本地运行（摘要）

完整步骤（虚拟环境、依赖、`.env`、启动命令）见 **[仓库根目录 README.md](../README.md)** 中「启动后端」一节。

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
# 配置 backend/.env 后：
python run.py
```

浏览器打开：`http://127.0.0.1:8000/docs`。

---

## 常见问题

- **503 / RuntimeError 与 LLM 相关**：检查 `DEEPSEEK_API_KEY`；技术题库为空时创建会话会失败（见 `orchestrator` 中技术池校验）。
- **评估 400「面试尚未结束」**：只有全流程答完、`phase` 为 `completed` 后才能拉评估接口。
- **Postgres 相关**：未配置 `POSTGRES_DSN` 时仅内存会话；配置后启动时会尝试建表并持久化会话与报告缓存。
