# 前端调用接口说明

本文档列出前端需要调用的所有接口，包含请求/响应格式与调用示例。  
**Base URL**：假设后端服务根地址为 `http://localhost:8000`，接口前缀为 `/api/interview`。

---

## 一、通用

### 1. 健康检查

**GET** `/health`

用于检测服务与 Agent 是否就绪。

**请求**：无参数。

**响应示例**：
```json
{
  "status": "ok",
  "agent_ready": true
}
```

**调用示例**：
```bash
curl -X GET "http://localhost:8000/health"
```
```javascript
const res = await fetch('http://localhost:8000/health');
const data = await res.json();
// data.agent_ready === true 表示可开始面试
```

---

## 二、面试主流程（必用）

### 2. 上传并解析简历

**POST** `/api/interview/parse-resume`

上传 PDF 简历，返回结构化 JSON 与原始文本，供创建会话时使用。

**请求**：
- **Content-Type**：`multipart/form-data`
- **Body**：表单字段 `file`，值为 PDF 文件（key 名需为 `file`）

**响应**：
| 字段 | 类型 | 说明 |
|------|------|------|
| structured_resume | object | 结构化简历，含 name, contact, education, experience, skills, summary, raw_text 等 |
| raw_text | string | 从 PDF 提取的原始文本 |

**调用示例**：
```bash
curl -X POST "http://localhost:8000/api/interview/parse-resume" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/resume.pdf"
```
```javascript
const formData = new FormData();
formData.append('file', pdfFile); // File 对象，来自 <input type="file" />

const res = await fetch('http://localhost:8000/api/interview/parse-resume', {
  method: 'POST',
  body: formData,
});
const data = await res.json();
// data.structured_resume 用于 create-session 的 resume 字段
// data.raw_text 为原始文本
```

**错误**：非 PDF 返回 400；解析失败返回 400/500。

---

### 3. 创建面试会话（获取开场）

**POST** `/api/interview/create-session`

根据岗位描述和简历创建会话，并返回开场表述（如「你好，欢迎参加本次面试，请先做个自我介绍」）。

**请求**：
- **Content-Type**：`application/json`
- **Body**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| jd | string | 是 | 岗位描述（JD） |
| resume | string \| object | 是 | 简历。可为 parse-resume 返回的 structured_resume，或任意简历 JSON/字符串 |

**请求示例**：
```json
{
  "jd": "后端开发工程师，要求熟悉 Python、分布式系统，有微服务经验。",
  "resume": {
    "name": "张三",
    "education": [...],
    "experience": [...],
    "skills": ["Python", "Redis"],
    "summary": "...",
    "raw_text": "..."
  }
}
```

**响应**：
| 字段 | 类型 | 说明 |
|------|------|------|
| session_id | string | 会话 ID，后续 next-question、evaluation 均需携带 |
| first_question | string | 开场表述，直接展示给用户（如「你好，欢迎参加本次面试，请先做个自我介绍」） |

**调用示例**：
```bash
curl -X POST "http://localhost:8000/api/interview/create-session" \
  -H "Content-Type: application/json" \
  -d '{"jd":"后端开发工程师...","resume":{...}}'
```
```javascript
const res = await fetch('http://localhost:8000/api/interview/create-session', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    jd: '后端开发工程师，要求...',
    resume: structuredResume, // 来自 parse-resume 或手填
  }),
});
const { session_id, first_question } = await res.json();
// 保存 session_id，并展示 first_question 作为第一句面试官话术
```

**错误**：503 表示 Agent 未就绪（如未配置 DEEPSEEK_API_KEY）；500 为服务异常。

---

### 4. 提交回答并获取下一题

**POST** `/api/interview/next-question`

用户回答当前问题/开场后，提交回答内容，获取下一道问题；若面试结束则返回结束语。

**请求**：
- **Content-Type**：`application/json`
- **Body**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| session_id | string | 是 | 创建会话时返回的 session_id |
| user_answer | string | 是 | 用户对上一问/开场的回答（支持语音转文字后的文本） |

**请求示例**：
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_answer": "我是张三，计算机专业，有两年 Python 后端经验..."
}
```

**响应**：
| 字段 | 类型 | 说明 |
|------|------|------|
| question | string | 下一道问题；若面试已结束则为结束语内容 |
| question_number | number | 当前问题序号（第几题） |
| interview_ended | boolean | 是否已结束面试。为 true 时不应再提交回答，应引导用户「查看面试结果」 |
| end_message | string \| null | 仅当 interview_ended 为 true 时有值，为结束语全文 |

**调用示例**：
```bash
curl -X POST "http://localhost:8000/api/interview/next-question" \
  -H "Content-Type: application/json" \
  -d '{"session_id":"...","user_answer":"用户回答内容"}'
```
```javascript
const res = await fetch('http://localhost:8000/api/interview/next-question', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    session_id: sessionId,
    user_answer: userAnswer,
  }),
});
const data = await res.json();

if (data.interview_ended) {
  // 展示 data.question 或 data.end_message 作为结束语，并显示「查看面试结果」按钮
} else {
  // 展示 data.question 作为下一道题，继续收集用户回答
}
```

**错误**：404 表示 session_id 不存在；503 为 Agent 异常；500 为服务异常。

---

### 5. 获取会话摘要（可选）

**GET** `/api/interview/session/{session_id}`

获取当前会话的摘要与完整问答历史，可用于「回顾本场面试」等。

**请求**：
- **路径参数**：`session_id`（字符串）

**响应**：
| 字段 | 类型 | 说明 |
|------|------|------|
| session_id | string | 会话 ID |
| jd | string | 岗位描述 |
| question_count | number | 问题总数 |
| created_at | string | 创建时间（ISO 8601） |
| updated_at | string | 更新时间（ISO 8601） |
| qa_history | array | 问答列表。每项含 question, answer, timestamp, evaluation（若有） |

**调用示例**：
```bash
curl -X GET "http://localhost:8000/api/interview/session/550e8400-e29b-41d4-a716-446655440000"
```
```javascript
const res = await fetch(`http://localhost:8000/api/interview/session/${sessionId}`);
const data = await res.json();
```

**错误**：404 表示会话不存在。

---

### 6. 查看面试评估结果

**GET** `/api/interview/session/{session_id}/evaluation`

面试结束后（next-question 返回 `interview_ended: true`），用本接口拉取完整评估，用于「查看面试结果」页：综合得分、双雷达图、能力分析、面试复盘、总点评与提升建议。

**请求**：
- **路径参数**：`session_id`（字符串）

**响应**：JSON 对象，结构如下。

| 字段 | 类型 | 说明 |
|------|------|------|
| session_id | string | 会话 ID |
| overall_score | number | 综合得分（0–100） |
| technical_radar | object | 技术雷达五维度（0–100），用于绘制技术雷达图 |
| non_technical_radar | object | 非技术雷达五维度（0–100），用于绘制非技术雷达图 |
| ability_analysis | object | 技术/非技术各维度的文字评价 |
| interview_replay | array | 面试复盘：每道题的问题、出题思路、回答摘要、本题得分、优化建议 |
| final_summary | object | 总点评与个人提升建议 |

**technical_radar 字段**（均为 0–100）：
- `language_core`：语言核心功底（如 C++/Java）
- `data_structure_algorithm`：数据结构与算法
- `system_design`：系统设计与架构
- `network_concurrency`：网络编程与并发
- `engineering_tools`：工程实践与工具链

**non_technical_radar 字段**（均为 0–100）：
- `self_awareness`：自我认知
- `learning_ability`：学习能力
- `career_professionalism`：职业规划与职业素养
- `teamwork`：团队协作能力
- `stress_resistance`：抗压能力

**ability_analysis**：
- `technical`：对象，key 与 technical_radar 一致，值为该维度的文字评价
- `non_technical`：对象，key 与 non_technical_radar 一致，值为该维度的文字评价

**interview_replay 每项**：
- `question`：问题描述
- `question_intent`：出题思路
- `answer_summary`：用户回答摘要
- `score`：本题得分（0–100）
- `improvement_suggestion`：优化建议

**final_summary**：
- `total_comment`：整场面试总点评
- `improvement_suggestions`：个人提升建议

**响应示例（结构）**：
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "overall_score": 78.5,
  "technical_radar": {
    "language_core": 80,
    "data_structure_algorithm": 75,
    "system_design": 82,
    "network_concurrency": 70,
    "engineering_tools": 85
  },
  "non_technical_radar": {
    "self_awareness": 80,
    "learning_ability": 85,
    "career_professionalism": 75,
    "teamwork": 82,
    "stress_resistance": 78
  },
  "ability_analysis": {
    "technical": {
      "language_core": "对语言核心掌握较好...",
      "data_structure_algorithm": "...",
      "system_design": "...",
      "network_concurrency": "...",
      "engineering_tools": "..."
    },
    "non_technical": {
      "self_awareness": "...",
      "learning_ability": "...",
      "career_professionalism": "...",
      "teamwork": "...",
      "stress_resistance": "..."
    }
  },
  "interview_replay": [
    {
      "question": "请先做个自我介绍",
      "question_intent": "考察表达与自我认知",
      "answer_summary": "用户简要介绍了教育背景与项目经历...",
      "score": 82,
      "improvement_suggestion": "可补充与岗位相关的技术栈..."
    }
  ],
  "final_summary": {
    "total_comment": "整体表现中等偏上，技术基础扎实...",
    "improvement_suggestions": "建议加强系统设计表述与项目复盘深度..."
  }
}
```

**调用示例**：
```bash
curl -X GET "http://localhost:8000/api/interview/session/550e8400-e29b-41d4-a716-446655440000/evaluation"
```
```javascript
const res = await fetch(
  `http://localhost:8000/api/interview/session/${sessionId}/evaluation`
);
const data = await res.json();

// 展示综合得分
console.log(data.overall_score);

// 绘制技术雷达图：data.technical_radar 的 5 个字段
// 绘制非技术雷达图：data.non_technical_radar 的 5 个字段

// 能力分析文案：data.ability_analysis.technical / data.ability_analysis.non_technical

// 面试复盘列表：data.interview_replay

// 总点评与建议：data.final_summary.total_comment, data.final_summary.improvement_suggestions
```

**错误**：404 会话不存在；400 表示没有已回答问题；503/500 为评估生成失败。

---

## 三、推荐前端调用顺序

1. **面试前**  
   - 可选：`POST /api/interview/parse-resume` 上传简历，得到 `structured_resume`。  
   - `POST /api/interview/create-session`，传入 `jd` 与 `resume`（可为 parse-resume 结果或手填），保存返回的 `session_id`，并展示 `first_question`。

2. **面试中**  
   - 用户每答完一题，调用 `POST /api/interview/next-question`，传入 `session_id` 与 `user_answer`。  
   - 若响应中 `interview_ended === true`，展示 `question` 或 `end_message` 作为结束语，并显示「查看面试结果」。

3. **面试后**  
   - 用户点击「查看面试结果」时，调用 `GET /api/interview/session/{session_id}/evaluation`，用返回数据渲染：综合得分、双雷达图、能力分析、面试复盘、总点评与提升建议。

---

## 四、可选接口（非主流程）

### 分析单次回答并生成报告

**POST** `/api/interview/analyze-answer-report`

根据单次用户回答（及可选的原问题、JD、简历）生成一段分析报告，不依赖会话。可用于「单题解析」等能力。

**请求**：`application/json`

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| user_answer | string | 是 | 用户回答内容 |
| question_asked | string | 否 | 当时的问题（便于上下文） |
| jd | string | 否 | 岗位描述 |
| resume | string \| object | 否 | 简历 |

**响应**：`{ "report": "分析报告全文（字符串）" }`

```javascript
const res = await fetch('http://localhost:8000/api/interview/analyze-answer-report', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    user_answer: '...',
    question_asked: '...',
    jd: '...',
    resume: { ... },
  }),
});
const { report } = await res.json();
```

---

以上为前端需要调用的接口及详细调用方式；预留接口（如 emotion-stub、follow-up）未列入，可按后续需求再补充。
