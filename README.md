## 项目简介

这是一个面向 **应届毕业生互联网岗位** 的端到端「模拟面试 AI Agent」系统，包含：

- **后端服务（FastAPI + Agno + DeepSeek）**：负责多 Agent 协作的提问策略、交互式面试流程、整场评估报告等核心能力。
- **前端 App（Android / Jetpack Compose）**：提供语音/视频面试、岗位与简历管理、学习与反馈等场景。
- **独立 ASR 服务（FastAPI）**：负责伪实时语音识别，并预留情绪/状态感知能力。

核心创新点是：通过 **Director 系列 Agent** 将「面试官如何设问与追问」策略结构化建模，让系统不仅能“出题”，还能以 **技术 + 行为面双通道** 持续、成体系地深挖候选人能力。

---

## 目录结构总览

项目根目录下主要模块如下：

```text
interview_agent_fs/
├── front/                 # Android 客户端（Jetpack Compose）
├── backend/               # 模拟面试后端（FastAPI + Agno + DeepSeek）
├── asr_service/           # 独立 ASR & 情绪占位服务（FastAPI）
└── .git/                  # Git 版本控制
```

### backend（核心 B 角色服务）

```text
backend/
├── main.py                # 本地快速验证脚本（直接调用 Interviewer Agent 做开场提问测试）
├── run.py                 # 启动 FastAPI 服务入口
├── requirements.txt       # 后端 Python 依赖
├── README.md              # 后端模块使用说明与 API 概览
└── app/
    ├── main.py            # FastAPI 应用入口（注册路由 / 健康检查 / Agent 预热）
    ├── api/
    │   ├── router.py      # 统一挂载 /api 路由
    │   └── v1/
    │       ├── api.py     # v1 版本聚合
    │       └── endpoints/
    │           └── interview.py  # 面试域所有 HTTP 接口
    ├── schemas/
    │   └── interview/
    │       ├── session.py       # 会话相关请求/响应模型
    │       ├── upload.py        # 简历上传解析模型
    │       ├── resume.py        # 结构化简历模型
    │       └── evaluation.py    # 整场评估结果模型
    └── services/
        ├── interview/
        │   ├── session.py       # InterviewSession 状态管理 & 下一题生成主流程
        │   ├── workflow.py      # Director 工作流编排（调用 Supervisor）
        │   └── evaluation.py    # 整场评估封装
        ├── llm/
        │   ├── interviewer.py        # Interviewer Agent（开场 + 问题润色）
        │   ├── director.py           # Director Supervisor（技术/行为面策略选择）
        │   ├── director_technical.py # Director Agent1：技术面试官/技术策略
        │   ├── director_behavioral.py# Director Agent2：非技术面试官/行为面策略
        │   ├── perception.py         # Perception Agent：非语言信号结构化感知（预留）
        │   └── evaluator.py          # Evaluator Agent：整场面试评估
        └── resume/
            └── parser.py        # 简历 PDF 文本提取 + 结构化解析
```

### front（Android 客户端）

```text
front/
├── app/src/main/java/com/example/interviewagent/
│   ├── MainActivity.kt            # 应用入口
│   ├── ui/screen/                 # 各业务页面（登录、注册、岗位管理、语音/视频面试等）
│   └── ui/theme/                  # 主题与配色
└── app/src/main/res/              # 资源文件（strings、colors、xml 等）
```

### asr_service（语音识别与情绪占位）

```text
asr_service/
├── main.py          # ASR FastAPI 服务入口
├── start_asr.bat    # Windows 快速启动脚本
├── requirements.txt # ASR 服务依赖
└── README.md        # ASR 服务说明与 API 文档
```

---

## 核心业务流程总览

### 1. 简历上传与解析（可选）

- **请求**：前端调用后端 `POST /api/interview/parse-resume` 上传 PDF 简历文件。
- **后端处理**：
  - 使用 `resume/parser.py` 提取 PDF 文本。
  - 通过 LLM 将简历粗解析为 `StructuredResume`（结构化 JSON），并保留 `raw_text`。
- **输出**：结构化简历 + 原文文本，可直接用于创建面试会话。

### 2. 创建面试会话与开场问题

- **请求**：`POST /api/interview/create-session`
  - `jd`：岗位描述
  - `resume`：简历（可以是字符串，也可以是结构化 JSON）
  - `pressure_mode`：可选，`gentle` / `normal` / `stress`
- **后端流程**：
  - 在 `services/interview/session.py` 中创建 `InterviewSession`，分配 `session_id`。
  - 通过 `Interviewer.analyze_position_and_greet(jd, resume)` 生成开场问候 + 第一题。
  - 将问题写入 `qa_history`，并返回给前端。

### 3. 提交回答并生成下一题（Director 介入的核心链路）

- **请求**：`POST /api/interview/next-question`
  - `session_id`：会话 ID
  - `user_answer`：用户刚刚的回答（文本，可来自 ASR）
- **后端主流程**（`services/interview/session.generate_next_question`）：
  1. 将回答写入 `InterviewSession.qa_history`。
  2. 调用 `_compact_history_text` 将历史问答压缩成短文本，控制 token。
  3. 基于上一题的 `question_plan` 与当前进度，判断本轮是否要 **沿着既定计划深挖**：
     - 若上一题为技术题且 `depth_plan` 存在，在题数和覆盖度允许的前提下，直接调用 **技术 Director** 并传入 `depth_hint`。
     - 若上一题为行为面题且 `star_plan` 存在，在题数和覆盖度允许的前提下，直接调用 **行为面 Director** 并传入 `star_hint`。
  4. 否则走默认路径：通过 `workflow.plan_next_question_with_workflow` 调用 **Director Supervisor**，由其综合 JD / 简历 / 历史 / 进度在技术 & 行为面之间做决策。
  5. 得到结构化的 `question_plan` 后，交给 `Interviewer.render_question_from_draft` 按会话级 `pressure_mode` 做语言润色，形成最终问题文本。
  6. 将问题 + `meta`（领域、出题理由、能力标签、深挖计划等）写入 `qa_history`，返回 `NextQuestionResponse`。

### 4. 整场面试评估

- **请求**：`GET /api/interview/session/{session_id}/evaluation`
- **后端处理**：
  - 从 `InterviewSession` 读取全部已回答问题及其 `meta`。
  - 调用 `Evaluator Agent` 生成：
    - 综合得分 `overall_score`
    - 技术/非技术双雷达图数据
    - 每题复盘（出题意图、回答摘要、本题得分、建议）
    - 总点评与提升建议

---

## Director 系列 Agent 设计（项目核心创新点）

> 本节是后续「Director 问题设置与追问逻辑」的设计基线，后续在 `services/llm` 代码中会根据这里的约定进一步细化 prompt 与调用方式。

### 1. 角色划分

- **Interviewer Agent**（对话面试官）
  - 负责与候选人对话：开场问候、自然语言表述问题。
  - 不决定“问什么”，只对 `question_draft` 做轻量润色，控制语气与礼貌度。

- **Director Agent1 – Technical Director**（技术面试官/技术策略）
  - 文件：`director_technical.py`
  - 职责：围绕 **语言核心、算法与数据结构、系统设计与架构、网络与并发、工程实践与工具链** 等维度设计技术提问路线。
  - 输出：技术向 `question_plan`，包括：
    - `domain`: `"technical"`
    - `question_draft`: 可直接发问的技术问题草稿
    - `reason`: 出题理由
    - `depth_plan`: 3–5 层技术深挖方向链路（每层包含“追问点 + 验证能力”）
    - `target_capabilities`: 技术能力标签
    - `is_follow_up` / `is_final_question`

- **Director Agent2 – Behavioral Director**（非技术面试官/行为面策略）
  - 文件：`director_behavioral.py`
  - 职责：围绕 **项目复盘、团队协作、冲突处理、抗压能力、学习成长、自我认知** 等行为面维度，基于 **STAR 方法论** 设计问题与追问。
  - 输出：行为面 `question_plan`，包括：
    - `domain`: `"non_technical"`
    - `question_draft`: 行为面问题草稿
    - `reason`: 出题理由
    - `star_plan`: 按 `S/T/A/R` 规划的深挖方向
    - `target_capabilities`: 软技能能力标签
    - `is_follow_up` / `is_final_question`

- **Director Supervisor**（提问策略调度者）
  - 文件：`director.py`
  - 职责：
    - 在 **不强制深挖** 时，根据 JD / 简历 / 历史对话 / 当前题号与剩余题数，选择本轮优先使用的 Director（技术 or 行为面）。
    - 默认策略为「技术与行为面轮换 + 一侧失败则回退到另一侧」，同时保留可扩展的高级策略空间（例如覆盖度约束、风险控制等）。
  - 输出：
    - `chosen_domain`: 选择的领域
    - `question_plan`: 当前采用的 plan
    - `alt_plan`: 另一侧的候选 plan（可选）
    - `supervisor_reason`: 策略选择理由，用于日志与可解释性。

### 2. 提问与追问的层次结构

整个「提问 → 追问 → 深挖」逻辑被显式拆成三层：

1. **问题草稿层（Question Draft）**
   - 由技术/行为 Director 生成的 `question_draft`。
   - 必须是一句可以直接发问的问题，不包含 Prompt 元指令。

2. **深挖计划层（Depth / STAR Plan）**
   - 技术侧：`depth_plan` 用列表规划 3–5 层「从表面到本质」的追问链路。
   - 行为侧：`star_plan` 用 `S/T/A/R` 四维展开情境、任务、行动、结果与复盘。
   - 该层并不直接暴露给候选人，而是供会话状态机在后续轮次决定是否继续按计划深挖。

3. **会话调度层（Session Orchestration）**
   - 在 `InterviewSession.generate_next_question` 中，根据：
     - 上一题 domain（技术/行为面）
     - 是否存在 `depth_plan` / `star_plan`
     - 当前连续同类题数量
     - 剩余题数以及技术/非技术覆盖情况
   - 决定本轮：
     - 是 **继续沿着计划深挖**（强制调用对应 Director，并设置 `is_follow_up=True`），还是
     - 交给 **Director Supervisor** 重新规划新的主题。

### 3. Prompt 设计的集成方式（与本 README 的关系）

为了让 Director prompt 具备 **稳定的结构化输出** 与 **可解释的策略空间**，推荐做法是：

- 在 `director_technical.py` 与 `director_behavioral.py` 中，将本 README 中关于：
  - 角色定义
  - 输出字段定义
  - 深挖计划设计原则
  - 会话调度约束（例如题目上限、技术/非技术覆盖）
  等内容，**提炼为简短的 system prompt 片段**，并在构造 `Agent` 时引入。
- 代码中目前已经有一版初始 instructions，后续可基于本 README 的约定进行增强，例如：
  - 更明确地约束 JSON 输出字段与取值范围；
  - 在 prompt 中嵌入「最多连续深挖次数」「剩余题数与覆盖度约束」等规则；
  - 通过 RAG（预留）将岗位通用知识库、算法题库、领导力模型等注入到 Router RAG 层。

下一步的工作，就是在 `services/llm` 模块中按照上述设计 **重构和细化 Director prompt**，使其真正体现出本项目主打的「问题设置与追问策略」创新点。

---

## 各服务运行方式（简要）

### 1. 启动后端（B 角色）

```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt

# 配置环境变量 .env
echo DEEPSEEK_API_KEY=your_api_key_here > .env

python run.py
```

启动后访问：

- 接口文档：`http://127.0.0.1:8000/docs`

### 2. 启动 ASR 服务

```bash
cd asr_service
conda create -n asr python=3.10 -y
conda activate asr
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8001
```

### 3. 启动 Android App

- 使用 Android Studio 打开 `front/` 目录。
- 同步 Gradle，选择对应模拟器或真机运行即可。

---

## 后续工作与扩展方向

- **精细化 Director Prompt 与多轮追问策略**：在 `director_technical.py` / `director_behavioral.py` / `director.py` 中引入基于本 README 的统一规范，将项目计划书（脑图）中关于面试阶段划分、压力控制、长程记忆等要素逐步融入 prompt。
- **接入真实 Router RAG**：替换当前技术/行为侧 RAG Mock，实现对算法库、系统设计案例、领导力模型等知识源的检索增强。
- **Perception Agent 深度集成**：将 ASR 与非语言信号分析（情绪、节奏、停顿等）结果结构化后，作为 Interviewer 语气调节与后续评估的补充输入。
- **更多岗位与行业模板**：在保持 Director 架构不变的前提下，为不同岗位/行业提供可配置的能力维度与提问策略模板。

