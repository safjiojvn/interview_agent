# app/ 后端应用结构说明

本目录为 FastAPI 后端应用包（`app`）。HTTP 路由在 `api/`，业务逻辑在 `services/`，请求/响应模型在 `schemas/`。

---

## 目录

- [1. 目录结构与职责](#1-目录结构与职责)
- [2. Multi-Agent 架构说明（Agno）](#2-multi-agent-架构说明agno)
- [3. 面试流程与数据传递（端到端）](#3-面试流程与数据传递端到端)
- [4. 前端对接 API（已实现）](#4-前端对接-api已实现)

---

## 1. 目录结构与职责

### 1.1 目录树

```
app/
├── __init__.py
├── main.py
├── api/
│   ├── __init__.py
│   ├── router.py
│   └── v1/
│       ├── __init__.py
│       ├── api.py
│       └── endpoints/
│           ├── __init__.py
│           └── interview.py
├── schemas/
│   ├── __init__.py
│   └── interview/
│       ├── __init__.py
│       ├── evaluation.py
│       ├── resume.py
│       ├── session.py
│       └── upload.py
└── services/
    ├── __init__.py
    ├── interview/
    │   ├── __init__.py
    │   ├── evaluation.py
    │   ├── session.py
    │   └── workflow.py
    ├── llm/
    │   ├── __init__.py
    │   ├── director.py
    │   ├── director_behavioral.py
    │   ├── director_technical.py
    │   ├── evaluator.py
    │   ├── interviewer.py
    │   └── perception.py
    └── resume/
        ├── __init__.py
        └── parser.py
```

### 1.2 `app/main.py`

| 项目 | 说明 |
|------|------|
| **作用** | FastAPI 应用入口，注册路由、提供根路径与健康检查 |
| **关键点** | `lifespan` 启动时预热面试官 Agent（`get_interview_agent`）；`app.include_router(api_router)` 挂载 `/api` 路由 |

### 1.3 `app/api/`（HTTP 路由层）

| 文件 | 说明 |
|------|------|
| `api/__init__.py` | 对外暴露 `api_router` |
| `api/router.py` | 聚合应用 API 路由，统一加前缀 `/api`，并挂载 v1 |
| `api/v1/api.py` | v1 路由聚合，把面试域 endpoints 挂载到 `/interview` |
| `api/v1/endpoints/interview.py` | 面试相关接口实现（会话、简历解析、评估） |

### 1.4 `app/services/`（业务逻辑层）

#### `services/interview/session.py`

- **会话管理**：内存存储 `_sessions`，数据结构 `InterviewSession` / `QAPair`
- **交互式面试**：创建会话、记录问答、根据 Multi-Agent 输出生成下一题，控制最多题目数与结束逻辑
- **深挖控制**：根据上一轮 `question_plan.depth_plan` / `star_plan` 决定是否继续由技术/行为 Director 深挖，并更新 `is_follow_up`、技术/非技术覆盖等关键字段
- **性能优化**：历史对话压缩（仅保留最近 N 轮 + 早期主题摘要）以减少 token

#### `services/interview/evaluation.py`

- **评估编排**：包装 LLM 输出，补齐 `session_id` 等字段，供 API 层直接返回
- **性能优化**：按 `session_id` + 问答指纹缓存评估结果，避免重复生成

#### `services/interview/workflow.py`

- **工作流编排**：将 Director Supervisor 串成一轮决策工作流，输出 `question_plan`；如果未来需要加入感知层，也可以在此扩展

#### `services/llm/interviewer.py`

- **对话 Agent（Interviewer）**：生成开场问候；对 Director 的 `question_draft` 做轻量渲染/润色（按压力模式选择语气），不改变考察意图
- **简历提示词格式化**：将文本/结构化简历统一转为 prompt 文本（用于对话上下文）

#### `services/llm/director.py`

- **Director Supervisor（团队 Leader）**：在不强制深挖时，基于 JD/简历 + 历史问答 + 进度信息选择本轮 active director（技术/非技术），并返回结构化 `question_plan`

#### `services/llm/director_technical.py`

- **Tech-Director**：生成技术向 `question_plan`（问题草稿 + 出题理由 + 深挖链路 `depth_plan` + 能力标签等），支持 Router-RAG 预留

#### `services/llm/director_behavioral.py`

- **Non-Tech Director**：生成行为/软技能向 `question_plan`（问题草稿 + 出题理由 + STAR 深挖计划 `star_plan` + 能力标签等）

#### `services/llm/perception.py`

- **Perception Agent**：仅负责将非语言信号结构化为 `emotion` / `stress` / `engagement` / … 等字段，不参与“问什么/谁来问”的决策

#### `services/llm/evaluator.py`

- **评估 Agent**：整场面试评估（两阶段：逐题复盘 → 综合评分与双雷达/建议）

#### `services/resume/parser.py`

- **简历解析**：PDF 提取文本（`pdfplumber`）→ LLM 结构化（若 Agent 不可用则返回“空壳结构 + raw_text”）

> **说明**：LLM 相关服务会读取环境变量 `DEEPSEEK_API_KEY` 并使用 Agno + DeepSeek 模型。若未配置 key 或运行环境缺少依赖，对应能力会返回不可用（接口层会以 503/400 等形式提示）。

### 1.5 `app/schemas/`（Pydantic 模型层）

| 文件 | 说明 |
|------|------|
| `schemas/__init__.py` | 聚合导出（可选使用） |
| `schemas/interview/resume.py` | 结构化简历相关模型（`StructuredResume` 等） |
| `schemas/interview/session.py` | 创建会话/下一题/会话摘要的请求响应模型 |
| `schemas/interview/evaluation.py` | 整场评估结果模型（双雷达、复盘条目、总结建议等） |
| `schemas/interview/upload.py` | 简历上传解析接口响应模型 |

---

## 2. Multi-Agent 架构说明（Agno）

本项目采用“职责明确、松耦合”的 Multi-Agent 设计，各 Agent 只做自己的事，通过 Workflow 与 Director Supervisor 协作完成面试推进。

### 2.1 Perception Agent（感知）

- **文件**：`services/llm/perception.py`
- **职责**：接收前端上传的非语言信号 `signals`（语音情绪/语速/停顿/眼神等），用固定 prompt 将其压缩成结构化摘要
- **输入**：`signals: dict`，不直接接收 JD/简历，只在提示词中说明“这是某场面试过程中的非语言表现”
- **输出**：JSON 结构，如 `emotion_label`、`stress_level`、`engagement_level`、`risk_flags` 等，仅供后续语气调整/分析用
- **边界**：不参与“问什么/谁来问”的决策；不会影响问题内容，只是感知层

### 2.2 Tech-Director（技术面试官/技术策略）

- **文件**：`services/llm/director_technical.py`
- **职责**：从岗位 JD、简历与历史问答中抽取本轮技术考察的重点，并生成一个**结构化技术出题计划** `question_plan`

**关键输出字段（question_plan）**

| 字段 | 含义 |
|------|------|
| `domain` | `"technical"`，标识为技术题 |
| `question_draft` | 给候选人的“问题草稿”，已经是可以直接发问的自然语言（例如“请你讲讲一次你优化数据库性能的经历……”） |
| `reason` | 为什么要出这道题（后续用于评估报告/复盘，不直接展示给候选人） |
| `depth_plan` | 技术深挖路线，例如“深挖第1层：追问方向 + 要验证的技术点” |
| `target_capabilities` | 本题主要考察的技术能力维度，如 `"language_core"`, `"system_design"` |
| `is_follow_up` | 本轮题是否是对上一轮的追问（True=追问/深挖，False=新话题） |
| `is_final_question` | 是否标记为“最后一题”（会话层可据此收尾） |

**Prompt 设计要点**

- 明确角色：“技术策略 Director，不直接负责对话，只产出技术问题草稿 + 深挖计划”
- 要求输出严格 JSON（支持 ```json``` 包裹），字段不可缺失
- 强调 `question_draft` 必须是**可直接发问的问题句子**，不能是“请出一道题”之类的元指令

**兜底逻辑**

- 若 LLM 未返回有效 `question_draft`，使用 `_fallback_technical_question(jd, resume_text)` 生成一条通用技术问题，并补齐 `reason` / `depth_plan` / `target_capabilities`，保证永远有可发问的问题

### 2.3 Non-Tech Director（非技术面试官/行为面策略）

- **文件**：`services/llm/director_behavioral.py`
- **职责**：围绕项目经历、团队协作、冲突处理、抗压、学习成长等维度，按 STAR 方法论生成行为/软技能问题的 `question_plan`

**关键输出字段（question_plan）**

| 字段 | 含义 |
|------|------|
| `domain` | `"non_technical"`，非技术/行为面题 |
| `question_draft` | 行为面问题草稿（例如“请你分享一次在高压项目下推进交付的具体经历……”） |
| `reason` | 出题意图，用于评估与复盘 |
| `star_plan` | 按 STAR 四个维度给出的深挖路线，例如：S：情境如何设定/引导；T：任务/目标如何明确；A：行为/行动要追问到什么程度；R：结果与复盘要追问哪些要点 |
| `target_capabilities` | 行为面能力标签，如 `"teamwork"`, `"stress_resistance"` |
| `is_follow_up` / `is_final_question` | 含义同技术侧 |

**Prompt 设计要点**

- 强调使用 STAR 框架规划 3–5 层追问链路，从“发生了什么”深入到“证据/影响/反思”
- 输出为 JSON，仅包含策略字段和问题草稿，不输出解释文本

**兜底逻辑**

- 若 LLM 未给出有效 `question_draft`，用 `_fallback_behavioral_question(jd)` 生成一条行为面通用题，确保行为面始终有题可问

### 2.4 Director Supervisor（团队 Leader）

- **文件**：`services/llm/director.py`
- **职责**：在**不强制深挖的前提下**，综合 JD/简历/历史问答与进度信息，选择本轮 active director（技术 or 非技术），并返回聚合结果

**核心函数**：`suggest_next_question_plan(jd, resume, history_text, current_count, remaining) -> dict`

**返回结构**

| 字段 | 含义 |
|------|------|
| `chosen_domain` | `"technical"` \| `"non_technical"` \| `"unknown"`，本轮默认选用的领域 |
| `question_plan` | 对应领域 Director 的 `question_plan` |
| `alt_plan` | 另一侧的备选 plan（若已调用） |
| `supervisor_reason` | Supervisor 的选择理由，供日志/调试使用 |

**策略要点**

- 简单轮换策略：偶数题偏技术，奇数题偏非技术
- 为减少 LLM 次数：先按策略选择一侧 Director 调用；如果该侧未能生成有效 `question_draft`，再调用另一侧兜底

**注意**：当会话层决定“按 `depth_plan` / `star_plan` 强制深挖”时，会**绕过** Director Supervisor，直接点对点调用技术/行为 Director，这样 Supervisor 只处理“正常切换场景”

### 2.5 Interviewer（对话 Agent）

- **文件**：`services/llm/interviewer.py`
- **职责**
  - `analyze_position_and_greet(jd, resume)`：根据岗位 + 简历生成开场问候/第一题
  - `render_question_from_draft(question_draft, pressure_mode)`：在不改变考察意图的前提下，对 Director 给出的 `question_draft` 做**轻量自然语言润色**
- **Prompt 设计要点**
  - 强调“你是互联网行业面试官，用自然、专业的中文与候选人交流”
  - 约束：不能改变问题意图、不能引入无关信息，只能在措辞/语气/过渡上做小幅调整
  - 引入压力模式：`pressure_mode = "gentle"` \| `"normal"` \| `"stress"`，由前端在创建会话时配置并保存在 `InterviewSession` 中；Prompt 内根据模式插入不同的语气说明（温柔模式：更多肯定、鼓励、柔和过渡；正常模式：中性、专业；压力模式：更直接、更追问本质，但保持专业不攻击）
- **边界**：不负责“出题内容”，不调用任何 Director；只对现有 `question_draft` 做润色；若 LLM 不可用，则直接返回原始 `question_draft` 作为降级路径

### 2.6 Evaluator（评估 Agent）

- **文件**：`services/llm/evaluator.py`
- **职责**：根据完整的问答历史生成整场面试评估，包括技术/非技术双雷达、逐题复盘与总结建议
- **Prompt 设计要点**：通常采用“两阶段策略”：先对每题生成简短复盘/评分，再综合成整体报告；结合 `question_plan.reason`、`target_capabilities`、`is_follow_up` 等上下文信息（以及会话中保存的每题 `meta`），解释“为什么给出这个评分/建议”
- **性能优化**：使用答案指纹（基于 `session_id` + QA 内容的 hash）做缓存，避免重复评估相同会话

---

## 3. 面试流程与数据传递（端到端）

下面描述前端按钮交互下，后端如何在 Multi-Agent 之间传递数据并推进面试。

### 3.1 开始面试：创建会话并得到第一题

- **前端调用**：`POST /api/interview/create-session`（`jd` + `resume`，可选 `pressure_mode`）
- **后端**：`api/v1/endpoints/interview.py` → `services/interview/session.create_interview_session`；通过 `Interviewer.analyze_position_and_greet(jd, resume)` 生成 `first_question`
- **返回**：`session_id` + `first_question`

### 3.2 下一题：提交回答并生成下一题（核心链路）

- **前端调用**：`POST /api/interview/next-question`（`session_id` + `user_answer`）
- **后端核心流程**：`services/interview/session.generate_next_question`

1. **更新会话**：把本轮 `user_answer` 写入 `session.qa_history[-1].answer`
2. **压缩历史**：将全量 `qa_history` 压缩为 `history_text`（最近 N 轮 + 早期主题摘要），用于降低后续 LLM 调用的 token 数
3. **决定是否“按计划深挖”**
   - 如果上一轮为技术题，且 `last_question_plan.depth_plan` 非空，并且：当前连续技术题数未超过 `MAX_TECH_FOLLOW_STREAK`；且在剩余题数较少时已经考察过非技术维度，则视为“继续按技术深挖计划提问”，本轮直接调用 `Tech-Director.suggest_technical_direction(..., depth_hint=depth_plan[0])`，并强制 `is_follow_up=True`
   - 如果上一轮为行为面题，且 `last_question_plan.star_plan` 非空，并且在剩余题数较少时已经考察过技术维度，则视为“继续按 STAR 计划深挖”，本轮直接调用 `Non-Tech Director.suggest_behavioral_direction(..., star_hint=star_plan[0])`，并强制 `is_follow_up=True`
4. **否则：运行工作流 + Supervisor 默认决策**
   - 通过 `services/interview/workflow.plan_next_question_with_workflow(...)` 调用 `Director Supervisor.suggest_next_question_plan(...)`：综合 `jd` / `resume` / `history_text` / `current_count` / `remaining`；默认采用“技术/非技术轮换 + 一侧失败再 fallback 到另一侧”的策略；返回 `chosen_domain`、`question_plan`（内部已保证 `question_draft` 不为空）、`supervisor_reason`
5. **记录 plan 与维度覆盖**
   - 将本轮的 `question_plan` 与 `chosen_domain` 写入 `InterviewSession.last_question_plan` / `last_chosen_domain`
   - 更新统计字段：`tech_streak`（连续技术题轮数）；`has_technical` / `has_non_technical`（是否已出现过技术/非技术题，用于在题数将尽时强制覆盖两侧能力维度）
6. **计算追问标记 `is_follow_up`**
   - 在“按 `depth_plan` / `star_plan` 强制深挖”的路径下，显式设置 `question_plan["is_follow_up"] = True`
   - 在默认路径下，由各自 Director 的 LLM 返回 `is_follow_up`（兜底时默认为 `False`）
   - 会话层统一读取 `is_follow_up = bool(question_plan.get("is_follow_up", False))`，并随接口返回
7. **自然语言渲染（带压力模式）**
   - 从会话中读取会话级压力模式 `pressure_mode`（`gentle` / `normal` / `stress`）
   - 调用 `Interviewer.render_question_from_draft(question_draft, pressure_mode)` 对 `question_draft` 做轻量润色：保留考察意图和核心信息；仅在语气、过渡、礼貌表达上做调整；确保输出是一句/一小段可直接对候选人说的话
8. **写入历史并返回**
   - 将最终 `question` 与本题 `meta`（reason、target_capabilities、domain、is_follow_up 等）追加到 `qa_history`
   - 返回给前端 `NextQuestionResponse`：`question`、`question_number`、`is_follow_up`、`interview_ended`、`end_message`（若触达最大题数上限则输出结束语）

### 3.3 查看报告：整场评估

- **前端调用**：`GET /api/interview/session/{session_id}/evaluation`
- **后端**：从会话读取全量 `qa_history`（含每题的 `meta`，只评估已回答的题）；`services/interview/evaluation.generate_interview_evaluation`：若命中缓存（问答指纹未变）直接返回；否则调用 `Evaluator.generate_interview_evaluation_llm(...)`，传入带 `meta` 的 `qa_items`，生成 `interview_replay`（逐题复盘）、`overall_score`、双雷达、能力分析与总建议

---

## 4. 前端对接 API（已实现）

> 所有路径均以服务地址为前缀，例如 `http://127.0.0.1:8000`。下列为**前端需要对接**的业务接口（不包含 `/docs`、`/openapi.json` 等文档/调试入口）。

### 4.1 上传并解析简历（PDF → 结构化 JSON）

| 项目 | 内容 |
|------|------|
| **方法** | `POST /api/interview/parse-resume` |
| **Content-Type** | `multipart/form-data` |
| **表单字段** | `file`：PDF 文件 |
| **响应** | `ParseResumeResponse`：`structured_resume`（结构化简历，可直接用于 create-session 的 `resume` 字段）、`raw_text`（从 PDF 提取的原始文本） |

### 4.2 创建面试会话并获取第一题（开场）

| 项目 | 内容 |
|------|------|
| **方法** | `POST /api/interview/create-session` |
| **请求体** | `CreateSessionRequest`：`jd`（岗位描述）、`resume`（简历，支持纯文本字符串或结构化 JSON）、`pressure_mode`（可选，`gentle` / `normal` / `stress`） |
| **响应** | `CreateSessionResponse`：`session_id`、`first_question` |

### 4.3 提交回答并获取下一题（或结束语）

| 项目 | 内容 |
|------|------|
| **方法** | `POST /api/interview/next-question` |
| **请求体** | `NextQuestionRequest`：`session_id`、`user_answer`（用户对上一个问题/开场表述的回答） |
| **响应** | `NextQuestionResponse`：`question`（下一题文本；若 `interview_ended=true` 则为结束语）、`question_number`（当前已问题数）、`is_follow_up`（是否为追问题）、`interview_ended`（是否结束）、`end_message`（结束语，仅结束时有值） |

### 4.4 获取会话详情（问答历史）

| 项目 | 内容 |
|------|------|
| **方法** | `GET /api/interview/session/{session_id}` |
| **响应** | `SessionSummaryResponse`：`session_id`、`jd`、`question_count`、`created_at`、`updated_at`、`qa_history`（问答列表：问题、回答、时间戳等） |

### 4.5 获取整场面试评估结果（结果页唯一接口）

| 项目 | 内容 |
|------|------|
| **方法** | `GET /api/interview/session/{session_id}/evaluation` |
| **说明** | 要求会话内至少有已回答的问题；评估会调用 LLM 生成 |
| **响应** | `InterviewEvaluationResponse`：`overall_score`、`technical_radar`（技术五维）、`non_technical_radar`（非技术五维）、`ability_analysis`（各维度文字评价）、`interview_replay`（逐题复盘：意图/摘要/得分/建议）、`final_summary`（总点评与提升建议） |
