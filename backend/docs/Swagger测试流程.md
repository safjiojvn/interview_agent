# 在 Swagger UI（`http://127.0.0.1:8000/docs`）测试全流程

## 前置条件

1. **启动服务**（在 `backend` 目录）：

   ```bash
   python run.py
   ```

   或：

   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```

2. **配置大模型**（终局评估与多轮出题依赖 LLM）：在项目或 `backend` 下配置 `.env`，至少包含：

   ```env
   DEEPSEEK_API_KEY=你的密钥
   ```

3. 浏览器打开：**http://127.0.0.1:8000/docs**

---

## 步骤一：展开 `interview` 分组

页面中找到 **`interview`** 标签，下面列出所有面试相关接口。

---

## 步骤二：`POST /api/interview/session` 创建会话

1. 点击 **`POST /api/interview/session`** → **Try it out**。
2. **Request body** 填入 JSON 示例（可按需修改 `jd`、`resume`）：

   ```json
   {
     "jd": "招聘后端开发工程师，要求熟悉 Python、MySQL、Redis。",
     "resume": "张三，计算机本科，后端约3年。项目：（1）电商平台订单中心：负责下单、拆单、订单状态机与接口幂等；Python + FastAPI + MySQL + Redis；Redis 做缓存、分布式锁与短时限流；MySQL 索引与慢查询优化。（2）支付对接：微信/支付宝回调验签、重复通知与超时补偿，离线对账脚本。（3）内部服务：部分模块 Go + gRPC，Docker 与 CI/CD 部署。技能：Python、Go、MySQL、Redis、REST、Docker。",
     "resume_url": null,
     "pressure_mode": "normal"
   }
   ```

   - 示例简历刻意写了多条项目与技术栈，便于在 Swagger 里测「围绕简历追问」。
   - `resume` 也可以是结构化对象（与 `parse-resume` 返回的 `structured_resume` 一致）。
   - `pressure_mode` 可选：`gentle`、`normal`、`stress`，可省略。
3. 点击 **Execute**。
4. 在 **Responses** 里确认状态码 `200`，记下返回中的：
   - **`session_id`**（后续所有请求都要用）；
   - **`first_question`**（第一题全文）。

---

## 步骤三：`POST /api/interview/answer` 循环答题

1. 点击 **`POST /api/interview/answer`** → **Try it out**。
2. Body 示例：

   ```json
   {
     "session_id": "这里粘贴步骤二返回的 session_id",
     "user_answer": "我对上一题的回答内容，可写多段测试文本。"
   }
   ```

3. **Execute**，查看响应：
   - 接口含义：每次提交的 **`user_answer`** 是对**上一道已出题**的回答；响应里的 **`question`** 是**下一题**（最后一轮结束时没有新题，见下）。
   - 推荐操作顺序：
     1. 第 1 次调用：`user_answer` 填写对 **`first_question`**（创建会话时那道题）的回答 → Execute。
     2. 第 2 次及以后：`user_answer` 填写对**上一次响应中 `question` 字段**的回答 → Execute。
     3. 重复直到 **`interview_ended`** 为 **`true`**（约十余轮，属正常）。
   - 当 **`interview_ended`** 为 **`true`** 时，**`question` / `end_message`** 为结束说明，无需再提交新的 `answer`。

4. 若返回 **`503`**，多为 LLM 未配置或超时，请检查 `DEEPSEEK_API_KEY` 与网络。

---

## 步骤四：`GET /api/interview/session/{session_id}/evaluation` 获取终局报告

**仅在 `interview_ended` 为 `true` 之后调用**，否则会 `400`（面试尚未结束）。

1. 点击 **`GET /api/interview/session/{session_id}/evaluation`** → **Try it out**。
2. **`session_id`** 路径参数填步骤二里的 **`session_id`**。
3. **Execute**。
4. 响应中包含：
   - **`overall_score`**、**`technical_radar`**、**`non_technical_radar`**；
   - **`interview_replay`**（逐题）；
   - **`report_markdown`**（完整 Markdown，含雷达图等）；
   - **`final_summary`** 等。

终局接口可能较慢（等待异步单题评估 + 综合 LLM），若超时可在服务端调大超时或稍后重试（有缓存时同一会话同指纹会快一些）。

---

## 步骤五（可选）：其它接口

| 接口 | 说明 |
|------|------|
| **`GET /api/interview/session/{session_id}`** | 查看会话摘要、`qa_history`、异步评估等。 |
| **`GET /api/interview/session/{session_id}/evaluation`** | 终局评估 JSON（结构化字段 + `report_markdown`）；App 端如何把雷达图插入报告见 [评估接口与前端报告展示.md](./评估接口与前端报告展示.md)。 |
| **`GET /api/interview/session/{session_id}/report.md`** | 与 `evaluation.report_markdown` 内容一致，便于浏览器下载 Markdown 文件。 |
| **`POST /api/interview/parse-resume`** | 上传 **PDF** 简历；返回的 `structured_resume` 可复制到 **`POST /session`** 的 `resume` 字段。 |

---

## 步骤六（可选）：健康检查

- **`GET /health`**：确认服务与 Agent 是否就绪（在 `default` 或根路径分组下，视 OpenAPI 分组而定）。

---

## 常见问题

1. **`Connection refused`**：未启动服务或端口不是 `8000`，请先启动并确认访问的是 `http://127.0.0.1:8000/docs`。
2. **`400` 面试尚未结束**：`evaluation` 调早了，请先按步骤三答到 **`interview_ended`: true**。
3. **`404` 会话不存在**：`session_id` 填错，或服务重启后会话丢失（当前为内存存储，重启后需从步骤二重来）。
4. **Swagger 里 Markdown 很长**：可只展开关心字段，或改用 **`report.md`** 下载查看。

---

按上述顺序即可完成：**创建会话 → 多轮答题 → 拉取终局评估** 的完整联调。
